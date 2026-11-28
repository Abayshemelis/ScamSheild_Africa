import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Check,
  CheckCircle2,
  ChevronRight,
  FileText,
  HelpCircle,
  History,
  Image as ImageIcon,
  Link2,
  Lock,
  MessageSquare,
  Mic,
  MicOff,
  ScanLine,
  Settings as SettingsIcon,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Upload,
} from "lucide-react";
import type { AnalysisResponse, InputType, LanguageInfo, RiskLevel, ScamReport } from "./types";

const API_BASE = "/api/v1";

type NavPage = "scan" | "history" | "report" | "guide" | "settings";

interface HistoryEntry {
  id: string;
  timestamp: string;
  preview: string;
  result: AnalysisResponse;
}

const RISK_STYLES: Record<RiskLevel, { badge: string; border: string; label: string }> = {
  high_risk: {
    badge: "bg-red-50 text-red-700 border-red-200",
    border: "border-red-200",
    label: "High Risk",
  },
  suspicious: {
    badge: "bg-amber-50 text-amber-800 border-amber-200",
    border: "border-amber-200",
    label: "Suspicious",
  },
  low_risk: {
    badge: "bg-emerald-50 text-emerald-800 border-emerald-200",
    border: "border-emerald-200",
    label: "Low Risk",
  },
  unknown: {
    badge: "bg-stone-100 text-stone-700 border-stone-300",
    border: "border-stone-300",
    label: "Unknown / Insufficient Evidence",
  },
};

export default function App() {
  const [navPage, setNavPage] = useState<NavPage>("scan");
  const [activeTab, setActiveTab] = useState<InputType>("message");
  const [languages, setLanguages] = useState<LanguageInfo[]>([]);
  const [selectedLang, setSelectedLang] = useState<string>("am");
  const [explanationLang, setExplanationLang] = useState<string>("am");
  const [backendOnline, setBackendOnline] = useState<boolean>(false);

  // Inputs
  const [messageText, setMessageText] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [transcriptOverride, setTranscriptOverride] = useState("");

  // Mic recording
  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const speechRecRef = useRef<any>(null);

  // Results, history, reports
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [reports, setReports] = useState<ScamReport[]>([]);

  // Report form
  const [reportType, setReportType] = useState<InputType>("message");
  const [reportContent, setReportContent] = useState("");
  const [reportDesc, setReportDesc] = useState("");
  const [reportPlatform, setReportPlatform] = useState("WhatsApp");
  const [reportSuccess, setReportSuccess] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((r) => setBackendOnline(r.ok))
      .catch(() => setBackendOnline(false));

    fetch(`${API_BASE}/languages`)
      .then((r) => r.json())
      .then((data: LanguageInfo[]) => setLanguages(data))
      .catch(() => setError("Could not reach backend API. Ensure FastAPI is running on port 8001."));

    fetch(`${API_BASE}/reports`)
      .then((r) => r.json())
      .then((data: ScamReport[]) => setReports(data))
      .catch(() => {});
  }, []);

  const currentLanguage = languages.find((l) => l.code === selectedLang);

  const pushHistory = (preview: string, res: AnalysisResponse) => {
    setHistory((prev) => [
      {
        id: Math.random().toString(36).slice(2, 8),
        timestamp: new Date().toLocaleTimeString(),
        preview: preview.slice(0, 90),
        result: res,
      },
      ...prev,
    ]);
  };

  const handleAnalyzeMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch(`${API_BASE}/analyze/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: messageText,
          language: selectedLang,
          explanation_language: explanationLang,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data: AnalysisResponse = await res.json();
      setResult(data);
      pushHistory(messageText, data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Message analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch(`${API_BASE}/analyze/url`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: urlInput,
          explanation_language: explanationLang,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data: AnalysisResponse = await res.json();
      setResult(data);
      pushHistory(urlInput, data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "URL analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeImage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!imageFile) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const form = new FormData();
      form.append("file", imageFile);
      form.append("language", selectedLang);
      form.append("explanation_language", explanationLang);
      const res = await fetch(`${API_BASE}/analyze/image`, { method: "POST", body: form });
      if (!res.ok) throw new Error(await res.text());
      const data: AnalysisResponse = await res.json();
      setResult(data);
      pushHistory(data.extracted_text || imageFile.name, data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeVoice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!audioFile && !transcriptOverride.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const form = new FormData();
      if (audioFile) {
        form.append("file", audioFile);
      } else {
        const silentWav = new Blob(
          [
            new Uint8Array([
              82, 73, 70, 70, 36, 0, 0, 0, 87, 65, 86, 69, 102, 109, 116, 32, 16, 0, 0, 0, 1, 0, 1, 0,
              64, 31, 0, 0, 128, 62, 0, 0, 2, 0, 16, 0, 100, 97, 116, 97, 0, 0, 0, 0,
            ]),
          ],
          { type: "audio/wav" }
        );
        form.append("file", silentWav, "dictated.wav");
      }
      form.append("language", selectedLang);
      form.append("explanation_language", explanationLang);
      if (transcriptOverride.trim()) {
        form.append("transcript_override", transcriptOverride.trim());
      }
      const res = await fetch(`${API_BASE}/analyze/voice`, { method: "POST", body: form });
      if (!res.ok) throw new Error(await res.text());
      const data: AnalysisResponse = await res.json();
      setResult(data);
      pushHistory(data.transcript || audioFile?.name || "Voice recording", data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Voice analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const startRecording = async () => {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      audioChunksRef.current = [];
      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) audioChunksRef.current.push(ev.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: "audio/webm" });
        setAudioFile(new File([blob], "mic-recording.webm", { type: "audio/webm" }));
        stream.getTracks().forEach((t) => t.stop());
      };
      recorder.start();
      mediaRecorderRef.current = recorder;

      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      if (SpeechRec) {
        const recognition = new SpeechRec();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = selectedLang === "am" ? "am-ET" : selectedLang;
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        recognition.onresult = (event: any) => {
          let combined = "";
          for (let i = 0; i < event.results.length; i++) {
            combined += event.results[i][0].transcript + " ";
          }
          setTranscriptOverride(combined.trim());
        };
        recognition.start();
        speechRecRef.current = recognition;
      }
      setIsRecording(true);
    } catch {
      setError("Microphone access denied or unavailable in this browser.");
    }
  };

  const stopRecording = () => {
    mediaRecorderRef.current?.stop();
    speechRecRef.current?.stop();
    setIsRecording(false);
  };

  const handleSubmitReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reportContent.trim()) return;
    setReportSuccess(null);
    try {
      const res = await fetch(`${API_BASE}/reports`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          report_type: reportType,
          content_reference: reportContent.slice(0, 500),
          description: reportDesc,
          source_platform: reportPlatform,
          language: selectedLang,
        }),
      });
      if (res.ok) {
        const created: ScamReport = await res.json();
        setReports((prev) => [created, ...prev]);
        setReportContent("");
        setReportDesc("");
        setReportSuccess(`Report #${created.id} submitted for review.`);
      }
    } catch {
      setError("Failed to submit report.");
    }
  };

  const tabItems: { id: InputType; title: string; subtitle: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "message", title: "Message", subtitle: "SMS, email or chat", icon: MessageSquare },
    { id: "url", title: "Website link", subtitle: "Check a suspicious URL", icon: Link2 },
    { id: "image", title: "Screenshot", subtitle: "Scan text in an image", icon: ImageIcon },
    { id: "voice", title: "Voice / Audio", subtitle: "Record or upload audio", icon: Mic },
  ];

  return (
    <div className="flex min-h-screen bg-[#F8F8F4] text-[#141E18]">
      {/* Left Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col justify-between bg-[#0F3122] px-4 py-6 text-white md:flex">
        <div className="space-y-8">
          {/* Brand */}
          <div className="flex items-center gap-3 px-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#B6EE6D] text-[#0F3122] shadow-sm">
              <ShieldCheck className="h-5 w-5 stroke-[2.2]" />
            </div>
            <div>
              <div className="text-[17px] font-bold leading-tight tracking-tight">ScamShield</div>
              <div className="text-[10px] font-semibold tracking-[0.18em] text-[#84A995]">AFRICA</div>
            </div>
          </div>

          {/* Workspace Nav */}
          <div className="space-y-1.5">
            <p className="px-3 pb-1 text-[10px] font-semibold tracking-[0.14em] text-[#6B907D]">
              WORKSPACE
            </p>
            <button
              type="button"
              onClick={() => setNavPage("scan")}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                navPage === "scan" ? "bg-[#1C4A35] text-white" : "text-[#B6CBC0] hover:bg-[#163D2B]"
              }`}
            >
              <ScanLine className={`h-4 w-4 ${navPage === "scan" ? "text-[#B6EE6D]" : ""}`} />
              New scan
            </button>
            <button
              type="button"
              onClick={() => setNavPage("history")}
              className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                navPage === "history" ? "bg-[#1C4A35] text-white" : "text-[#B6CBC0] hover:bg-[#163D2B]"
              }`}
            >
              <span className="flex items-center gap-3">
                <History className={`h-4 w-4 ${navPage === "history" ? "text-[#B6EE6D]" : ""}`} />
                Scan history
              </span>
              <span className="rounded-full bg-[#1F4E38] px-2 py-0.5 text-xs text-[#C8DFD2]">
                {history.length}
              </span>
            </button>
            <button
              type="button"
              onClick={() => setNavPage("report")}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                navPage === "report" ? "bg-[#1C4A35] text-white" : "text-[#B6CBC0] hover:bg-[#163D2B]"
              }`}
            >
              <FileText className={`h-4 w-4 ${navPage === "report" ? "text-[#B6EE6D]" : ""}`} />
              Report a scam
            </button>
          </div>

          {/* Resources Nav */}
          <div className="space-y-1.5">
            <p className="px-3 pb-1 text-[10px] font-semibold tracking-[0.14em] text-[#6B907D]">
              RESOURCES
            </p>
            <button
              type="button"
              onClick={() => setNavPage("guide")}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                navPage === "guide" ? "bg-[#1C4A35] text-white" : "text-[#B6CBC0] hover:bg-[#163D2B]"
              }`}
            >
              <BookOpen className={`h-4 w-4 ${navPage === "guide" ? "text-[#B6EE6D]" : ""}`} />
              Safety guide
            </button>
          </div>
        </div>

        {/* Bottom Sidebar Cards */}
        <div className="space-y-3">
          <div className="rounded-2xl border border-[#23543D] bg-[#163E2C] p-3.5">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <Lock className="h-3.5 w-3.5 text-[#B6EE6D]" />
              Your privacy matters
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-[#9BBAA9]">
              Scans are private and automatically deleted.
            </p>
          </div>

          <button
            type="button"
            onClick={() => setNavPage("settings")}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm text-[#B6CBC0] hover:bg-[#163D2B]"
          >
            <SettingsIcon className="h-4 w-4" />
            Settings
          </button>

          <button
            type="button"
            onClick={() => setNavPage("settings")}
            className="flex w-full items-center justify-between rounded-2xl border border-[#23543D] bg-[#143928] px-3 py-2.5 text-left hover:bg-[#1A4531]"
          >
            <div className="flex items-center gap-2.5">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#B6EE6D] text-xs font-bold text-[#0F3122]">
                ET
              </span>
              <div>
                <div className="text-xs font-semibold text-white">Ethiopia · Africa</div>
                <div className="text-[11px] text-[#9BBAA9]">
                  {languages.length} langs · {explanationLang.toUpperCase()}
                </div>
              </div>
            </div>
            <ChevronRight className="h-4 w-4 text-[#84A995]" />
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col">
        {/* Top Bar */}
        <header className="flex items-center justify-between px-6 py-4 md:px-10">
          <div className="flex items-center gap-2 md:hidden">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0F3122] text-[#B6EE6D]">
              <ShieldCheck className="h-4 w-4" />
            </div>
            <span className="font-bold text-[#0F3122]">ScamShield</span>
          </div>

          <div className="ml-auto flex items-center gap-3">
            <div className="flex items-center gap-2 rounded-full border border-stone-200 bg-white px-3.5 py-1.5 text-xs font-medium text-stone-600 shadow-2xs">
              <span
                className={`h-2 w-2 rounded-full ${
                  backendOnline ? "bg-emerald-500" : "bg-amber-500"
                }`}
              />
              {backendOnline ? "Protection services online" : "Backend connecting..."}
            </div>
            <div className="flex h-9 w-9 items-center justify-center rounded-full border border-stone-200 bg-white text-xs font-semibold text-stone-700">
              {explanationLang.toUpperCase()}
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-4xl flex-1 px-6 pb-14 pt-2 md:px-10">
          {navPage === "scan" && (
            <div className="space-y-6">
              {/* Hero */}
              <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
                <div>
                  <div className="inline-flex items-center gap-1.5 rounded-full bg-[#E9F3E4] px-3 py-1 text-[11px] font-semibold tracking-wider text-[#2B684A]">
                    <Sparkles className="h-3 w-3" />
                    AI-ASSISTED SCAM CHECKER
                  </div>
                  <h1 className="mt-3 text-4xl font-bold tracking-tight text-[#141E18] sm:text-5xl">
                    Not sure if it’s a scam?
                    <span
                      className="block font-normal italic text-[#2B684A]"
                      style={{ fontFamily: "'Instrument Serif', Georgia, serif" }}
                    >
                      Check it first.
                    </span>
                  </h1>
                  <p className="mt-3 max-w-xl text-sm leading-relaxed text-stone-600">
                    Analyze suspicious messages, links, screenshots, and voice recordings in seconds.
                    Get a clear explanation of the warning signs — in a language you understand.
                  </p>
                </div>

                <div className="flex items-center gap-2.5 self-start rounded-2xl border border-stone-200/80 bg-white/70 px-4 py-3 text-xs text-stone-600 md:self-end">
                  <Lock className="h-4 w-4 text-[#2B684A]" />
                  <div>
                    <div className="font-semibold text-[#141E18]">Private by design</div>
                    <div className="text-[11px] text-stone-500">We don’t store your personal content.</div>
                  </div>
                </div>
              </div>

              {/* Tabbed Scanner Card */}
              <div className="overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-sm">
                {/* 4 Tabs */}
                <div className="grid grid-cols-2 border-b border-stone-200 bg-[#F4F5F0] sm:grid-cols-4">
                  {tabItems.map(({ id, title, subtitle, icon: Icon }) => {
                    const isActive = activeTab === id;
                    return (
                      <button
                        key={id}
                        type="button"
                        onClick={() => {
                          setActiveTab(id);
                          setResult(null);
                          setError(null);
                        }}
                        className={`relative flex items-center gap-3 border-r border-stone-200/80 p-4 text-left transition last:border-r-0 ${
                          isActive
                            ? "bg-white text-[#141E18] shadow-[inset_0_-2px_0_#0F3122]"
                            : "text-stone-500 hover:bg-white/60 hover:text-stone-800"
                        }`}
                      >
                        <div
                          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
                            isActive ? "bg-[#E2F3D5] text-[#1D4B35]" : "bg-stone-200/70 text-stone-500"
                          }`}
                        >
                          <Icon className="h-5 w-5" />
                        </div>
                        <div className="min-w-0">
                          <div className="truncate text-sm font-semibold">{title}</div>
                          <div className="truncate text-[11px] text-stone-500">{subtitle}</div>
                        </div>
                        {isActive && (
                          <span className="absolute right-2.5 top-2.5 flex h-4 w-4 items-center justify-center rounded-full bg-[#0F3122] text-white">
                            <Check className="h-2.5 w-2.5 stroke-[3]" />
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>

                {/* Card Body */}
                <div className="p-6 sm:p-7">
                  {/* Language & Sample Selector */}
                  {activeTab !== "url" && (
                    <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-stone-200 bg-[#F8F8F4] px-4 py-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                          Language ({languages.length} samples)
                        </span>
                        {currentLanguage && (
                          <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-medium text-stone-600 border border-stone-200">
                            {currentLanguage.region} · {currentLanguage.readiness}
                          </span>
                        )}
                      </div>
                      <select
                        value={selectedLang}
                        onChange={(e) => setSelectedLang(e.target.value)}
                        className="rounded-xl border border-stone-300 bg-white px-3 py-1.5 text-sm font-medium text-[#141E18] focus:border-[#0F3122] focus:outline-none"
                      >
                        {languages.map((lang) => (
                          <option key={lang.code} value={lang.code}>
                            {lang.name} ({lang.native_name})
                          </option>
                        ))}
                      </select>
                    </div>
                  )}

                  {activeTab === "message" && (
                    <form onSubmit={handleAnalyzeMessage} className="space-y-4">
                      <div>
                        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#2B684A]">
                          MESSAGE ANALYSIS
                        </p>
                        <h2 className="mt-1 text-xl font-bold text-[#141E18]">
                          Paste the message you received
                        </h2>
                        <p className="mt-1 text-xs text-stone-500">
                          We’ll look for urgency, impersonation, payment requests, and other common scam signals.
                        </p>
                      </div>

                      {currentLanguage && (
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-xs text-stone-500">Sample messages:</span>
                          {currentLanguage.samples.map((s) => (
                            <button
                              key={s.id}
                              type="button"
                              onClick={() => setMessageText(s.text)}
                              className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                                s.label === "scam"
                                  ? "border-red-200 bg-red-50 text-red-700 hover:bg-red-100"
                                  : "border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
                              }`}
                            >
                              {s.label === "scam" ? "Scam" : "Legit"} · {s.category}
                            </button>
                          ))}
                        </div>
                      )}

                      <textarea
                        rows={4}
                        value={messageText}
                        onChange={(e) => setMessageText(e.target.value)}
                        placeholder="Paste the suspicious SMS, email, or chat message here..."
                        className="w-full rounded-2xl border border-stone-300 bg-[#FCFDFB] p-4 text-sm text-[#141E18] placeholder:text-stone-400 focus:border-[#0F3122] focus:outline-none"
                        required
                      />
                      <div className="flex items-center justify-between gap-4">
                        <span className="text-xs text-stone-400">
                          Explanation in:{" "}
                          <strong className="text-stone-600">{explanationLang.toUpperCase()}</strong>
                        </span>
                        <button
                          type="submit"
                          disabled={loading}
                          className="rounded-xl bg-[#0F3122] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[#194A34] disabled:opacity-50"
                        >
                          {loading ? "Analyzing..." : "Check message"}
                        </button>
                      </div>
                    </form>
                  )}

                  {activeTab === "url" && (
                    <form onSubmit={handleAnalyzeUrl} className="space-y-4">
                      <div>
                        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#2B684A]">
                          URL INSPECTION
                        </p>
                        <h2 className="mt-1 text-xl font-bold text-[#141E18]">
                          Enter the website link to inspect
                        </h2>
                        <p className="mt-1 text-xs text-stone-500">
                          Parsed safely offline without opening or fetching the link.
                        </p>
                      </div>
                      <input
                        type="text"
                        value={urlInput}
                        onChange={(e) => setUrlInput(e.target.value)}
                        placeholder="https://example.com/verify..."
                        className="w-full rounded-2xl border border-stone-300 bg-[#FCFDFB] p-4 text-sm text-[#141E18] placeholder:text-stone-400 focus:border-[#0F3122] focus:outline-none"
                        required
                      />
                      <div className="flex justify-end">
                        <button
                          type="submit"
                          disabled={loading}
                          className="rounded-xl bg-[#0F3122] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[#194A34] disabled:opacity-50"
                        >
                          {loading ? "Inspecting..." : "Check link"}
                        </button>
                      </div>
                    </form>
                  )}

                  {activeTab === "image" && (
                    <form onSubmit={handleAnalyzeImage} className="space-y-4">
                      <div>
                        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#2B684A]">
                          SCREENSHOT OCR
                        </p>
                        <h2 className="mt-1 text-xl font-bold text-[#141E18]">
                          Upload a screenshot or image
                        </h2>
                        <p className="mt-1 text-xs text-stone-500">
                          Extracts visible text via Tesseract OCR and checks it for scam indicators (JPEG, PNG, WebP).
                        </p>
                      </div>
                      <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-stone-300 bg-[#FCFDFB] p-7 text-center hover:border-[#0F3122]">
                        <Upload className="mb-2 h-6 w-6 text-stone-400" />
                        <span className="text-sm font-medium text-stone-700">
                          {imageFile ? imageFile.name : "Choose screenshot to scan"}
                        </span>
                        <input
                          type="file"
                          accept="image/png,image/jpeg,image/webp"
                          className="hidden"
                          onChange={(e) => setImageFile(e.target.files?.[0] || null)}
                        />
                      </label>
                      <div className="flex justify-end">
                        <button
                          type="submit"
                          disabled={loading || !imageFile}
                          className="rounded-xl bg-[#0F3122] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[#194A34] disabled:opacity-50"
                        >
                          {loading ? "Extracting & Scanning..." : "Scan screenshot"}
                        </button>
                      </div>
                    </form>
                  )}

                  {activeTab === "voice" && (
                    <form onSubmit={handleAnalyzeVoice} className="space-y-4">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#2B684A]">
                            VOICE &amp; AUDIO SCANNER
                          </p>
                          <h2 className="mt-1 text-xl font-bold text-[#141E18]">
                            Record or upload a voice message
                          </h2>
                          <p className="mt-1 text-xs text-stone-500">
                            Supports WAV, MP3, OGG, WebM, M4A (max 10 MB) or live microphone recording.
                          </p>
                        </div>
                        {!isRecording ? (
                          <button
                            type="button"
                            onClick={startRecording}
                            className="flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500"
                          >
                            <Mic className="h-4 w-4" />
                            Record voice
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={stopRecording}
                            className="flex animate-pulse items-center gap-2 rounded-xl bg-amber-600 px-4 py-2 text-xs font-semibold text-white"
                          >
                            <MicOff className="h-4 w-4" />
                            Stop recording
                          </button>
                        )}
                      </div>

                      <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-stone-300 bg-[#FCFDFB] p-6 text-center hover:border-[#0F3122]">
                        <Upload className="mb-1.5 h-5 w-5 text-stone-400" />
                        <span className="text-sm font-medium text-stone-700">
                          {audioFile ? `Selected: ${audioFile.name}` : "Or upload an audio file"}
                        </span>
                        <input
                          type="file"
                          accept="audio/*"
                          className="hidden"
                          onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
                        />
                      </label>

                      <div>
                        <label className="mb-1.5 block text-xs font-medium text-stone-600">
                          Speech Transcript (auto-captured if supported by browser, or type/edit spoken words)
                        </label>
                        <textarea
                          rows={3}
                          value={transcriptOverride}
                          onChange={(e) => setTranscriptOverride(e.target.value)}
                          placeholder="Optional: spoken words transcript..."
                          className="w-full rounded-2xl border border-stone-300 bg-[#FCFDFB] p-3.5 text-sm text-[#141E18] focus:border-[#0F3122] focus:outline-none"
                        />
                      </div>

                      <div className="flex justify-end">
                        <button
                          type="submit"
                          disabled={loading || (!audioFile && !transcriptOverride.trim())}
                          className="rounded-xl bg-[#0F3122] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[#194A34] disabled:opacity-50"
                        >
                          {loading ? "Scanning voice..." : "Scan voice"}
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              </div>

              {error && (
                <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                  {error}
                </div>
              )}

              {/* Result Card */}
              {result && (
                <section
                  className={`space-y-4 rounded-3xl border bg-white p-6 shadow-sm ${RISK_STYLES[result.risk_level].border}`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      {result.risk_level === "high_risk" && <ShieldAlert className="h-5 w-5 text-red-600" />}
                      {result.risk_level === "suspicious" && <AlertTriangle className="h-5 w-5 text-amber-600" />}
                      {result.risk_level === "low_risk" && <CheckCircle2 className="h-5 w-5 text-emerald-600" />}
                      {result.risk_level === "unknown" && <HelpCircle className="h-5 w-5 text-stone-500" />}
                      <span
                        className={`rounded-full border px-3 py-1 text-xs font-semibold ${RISK_STYLES[result.risk_level].badge}`}
                      >
                        {RISK_STYLES[result.risk_level].label}
                      </span>
                    </div>
                    <span className="text-xs text-stone-500">
                      Checks: {result.checks_performed.join(" → ")}
                    </span>
                  </div>

                  <p className="rounded-2xl bg-[#F8F8F4] p-4 text-sm leading-relaxed text-[#141E18]">
                    {result.explanation}
                  </p>

                  {(result.extracted_text || result.transcript) && (
                    <div className="rounded-2xl border border-stone-200 bg-[#FCFDFB] p-4">
                      <p className="text-xs font-semibold text-stone-500">
                        {result.input_type === "image" ? "OCR Extracted Text:" : "Voice Transcript:"}
                      </p>
                      <p className="mt-1 text-sm text-[#141E18]">
                        {result.extracted_text || result.transcript}
                      </p>
                    </div>
                  )}

                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-stone-500">
                        Evidence &amp; Indicators
                      </h3>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-stone-700">
                        {result.evidence.map((ev, i) => (
                          <li key={i}>{ev}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-stone-500">
                        Recommended Actions
                      </h3>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#1D4B35]">
                        {result.recommendations.map((rec, i) => (
                          <li key={i}>{rec}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  <div className="rounded-xl border border-stone-200 bg-[#F8F8F4] p-3 text-xs text-stone-500">
                    <strong>Limitations:</strong> {result.limitations.join(" ")}
                  </div>
                </section>
              )}
            </div>
          )}

          {navPage === "history" && (
            <div className="space-y-4">
              <h1 className="text-2xl font-bold text-[#141E18]">Session Scan History</h1>
              {history.length === 0 ? (
                <div className="rounded-2xl border border-stone-200 bg-white p-8 text-center text-sm text-stone-500">
                  No scans yet in this session. Go to <strong>New scan</strong> to check a message, link, screenshot, or voice clip.
                </div>
              ) : (
                <div className="space-y-3">
                  {history.map((item) => (
                    <div key={item.id} className="rounded-2xl border border-stone-200 bg-white p-4">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold uppercase text-stone-500">
                          {item.result.input_type} · {item.timestamp}
                        </span>
                        <span
                          className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                            RISK_STYLES[item.result.risk_level].badge
                          }`}
                        >
                          {RISK_STYLES[item.result.risk_level].label}
                        </span>
                      </div>
                      <p className="mt-2 text-sm text-[#141E18]">{item.preview}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {navPage === "report" && (
            <div className="space-y-6">
              <div>
                <h1 className="text-2xl font-bold text-[#141E18]">Report a Suspected Scam</h1>
                <p className="mt-1 text-sm text-stone-600">
                  Submit suspicious messages, links, screenshots, or voice calls for reviewer inspection.
                </p>
              </div>
              <form onSubmit={handleSubmitReport} className="space-y-4 rounded-3xl border border-stone-200 bg-white p-6">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-stone-600">Type</label>
                    <select
                      value={reportType}
                      onChange={(e) => setReportType(e.target.value as InputType)}
                      className="w-full rounded-xl border border-stone-300 bg-[#FCFDFB] px-3 py-2 text-sm"
                    >
                      <option value="message">Message</option>
                      <option value="url">Website URL</option>
                      <option value="image">Screenshot / Image</option>
                      <option value="voice">Voice / Phone Call</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-stone-600">Platform</label>
                    <select
                      value={reportPlatform}
                      onChange={(e) => setReportPlatform(e.target.value)}
                      className="w-full rounded-xl border border-stone-300 bg-[#FCFDFB] px-3 py-2 text-sm"
                    >
                      <option>WhatsApp</option>
                      <option>Telegram</option>
                      <option>SMS</option>
                      <option>Phone Call</option>
                      <option>Website</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">
                    Content or Reference
                  </label>
                  <textarea
                    rows={3}
                    value={reportContent}
                    onChange={(e) => setReportContent(e.target.value)}
                    placeholder="Paste the suspicious content, URL, or summary..."
                    className="w-full rounded-xl border border-stone-300 bg-[#FCFDFB] p-3 text-sm"
                    required
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">
                    Description (optional)
                  </label>
                  <input
                    type="text"
                    value={reportDesc}
                    onChange={(e) => setReportDesc(e.target.value)}
                    placeholder="How did you receive it?"
                    className="w-full rounded-xl border border-stone-300 bg-[#FCFDFB] px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  className="rounded-xl bg-[#0F3122] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#194A34]"
                >
                  Submit report
                </button>
                {reportSuccess && <p className="text-xs font-medium text-emerald-700">{reportSuccess}</p>}
              </form>

              {reports.length > 0 && (
                <div className="space-y-2">
                  <h2 className="text-sm font-semibold text-stone-700">Submitted Reports ({reports.length})</h2>
                  {reports.map((r) => (
                    <div key={r.id} className="flex items-center justify-between rounded-2xl border border-stone-200 bg-white px-4 py-3 text-sm">
                      <span className="truncate text-stone-700">
                        [{r.report_type}] {r.content_reference}
                      </span>
                      <span className="ml-3 shrink-0 rounded-full bg-stone-100 px-2.5 py-0.5 text-xs font-medium text-stone-600">
                        {r.status}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {navPage === "guide" && (
            <div className="space-y-4 rounded-3xl border border-stone-200 bg-white p-6">
              <h1 className="text-2xl font-bold text-[#141E18]">Safety Guide</h1>
              <ul className="list-disc space-y-2 pl-5 text-sm text-stone-700">
                <li>Never share your OTP, PIN, or mobile money password with anyone claiming to be bank or telecom support.</li>
                <li>Be skeptical of urgent threats ("your account will be blocked today") or prize claims requiring a processing fee.</li>
                <li>A <strong>Low Risk</strong> result is not a guarantee of safety — always verify directly using official channels.</li>
                <li>Voice scanning analyzes speech transcripts only; it does not detect AI voice cloning or caller-ID spoofing.</li>
              </ul>
            </div>
          )}

          {navPage === "settings" && (
            <div className="space-y-4 rounded-3xl border border-stone-200 bg-white p-6">
              <h1 className="text-2xl font-bold text-[#141E18]">Language &amp; Explanation Settings</h1>
              <div>
                <label className="mb-2 block text-sm font-medium text-stone-700">
                  Explanation Language
                </label>
                <select
                  value={explanationLang}
                  onChange={(e) => setExplanationLang(e.target.value)}
                  className="rounded-xl border border-stone-300 bg-[#FCFDFB] px-4 py-2.5 text-sm"
                >
                  <option value="am">አማርኛ (Amharic)</option>
                  <option value="en">English</option>
                  <option value="om">Afaan Oromoo</option>
                  <option value="sw">Kiswahili</option>
                  <option value="fr">Français</option>
                </select>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
