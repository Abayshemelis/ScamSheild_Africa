export type RiskLevel = "low_risk" | "suspicious" | "high_risk" | "unknown";
export type InputType = "message" | "url" | "image" | "voice";

export interface SampleMessage {
  id: string;
  label: "scam" | "legitimate";
  category: string;
  text: string;
  is_synthetic: boolean;
}

export interface LanguageInfo {
  code: string;
  name: string;
  native_name: string;
  script: string;
  region: string;
  readiness: "sample_baseline" | "evaluated";
  explanation_supported: boolean;
  samples: SampleMessage[];
}

export interface AnalysisResponse {
  input_type: InputType;
  risk_level: RiskLevel;
  language?: string | null;
  checks_performed: string[];
  indicators: string[];
  evidence: string[];
  explanation_language: string;
  explanation: string;
  recommendations: string[];
  limitations: string[];
  model_confidence?: number | null;
  ocr_status?: string | null;
  extracted_text?: string | null;
  stt_status?: string | null;
  transcript?: string | null;
  threat_intel_status?: string | null;
  normalized_url?: string | null;
}

export interface ScamReport {
  id: string;
  report_type: InputType;
  content_reference: string;
  description: string;
  source_platform: string;
  language?: string | null;
  status: "pending" | "under_review" | "verified" | "rejected";
  created_at: string;
}

