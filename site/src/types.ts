export interface CommentRecord {
  record_id: string;
  phase: string;
  platform: string;
  captured_date: string;
  source_ref: string;
  excerpt: string;
  primary_code: string;
  secondary_codes: string[];
  coding_rationale: string;
  coding_difficult: boolean;
}

export interface CommentsFile {
  dataset_version: string;
  generated_at: string;
  text_policy: string;
  records: CommentRecord[];
}

export interface SummaryFile {
  dataset_version: string;
  frozen_at: string;
  unit: string;
  total_collected: number;
  included: number;
  public_excerpt_records: number;
  restricted_included: number;
  pending_review: number;
  excluded: number;
  primary_code_counts_included: Record<string, number>;
  phase_counts_all: Record<string, number>;
  platform_counts_all: Record<string, number>;
  release_note: string;
}

export interface SourceEntry {
  source_id: string;
  title: string;
  author_org: string;
  date: string;
  type: string;
  url: string;
  accessed_date: string;
  rating: string;
  supports_claim: string;
  summary: string;
  verified: string;
  public_ok: boolean;
}

export interface SourceManifestFile {
  dataset_version: string;
  generated_at: string;
  purpose: string;
  source_count: number;
  sources: SourceEntry[];
}

export interface TimelineTrack {
  id: string;
  name: string;
  description: string;
}

export interface TimelineNode {
  id: string;
  track: string;
  date: string;
  title: string;
  summary: string;
  source_ids: string[];
  rating: string;
  url: string;
}

export interface TimelineFile {
  dataset_version: string;
  generated_at: string;
  tracks: TimelineTrack[];
  nodes: TimelineNode[];
}

export interface PerLabelMetric {
  precision: number;
  recall: number;
  f1: number;
  support: number;
}

export interface AuditFile {
  dataset_version: string;
  generated_at: string;
  pass1: {
    paired: number;
    missing_ids: string[];
    primary_accuracy: number;
    macro_f1: number;
    per_label: Record<string, PerLabelMetric>;
  };
  pass2: {
    paired: number;
    missing_ids: string[];
    primary_accuracy: number;
    macro_f1: number;
    per_label: Record<string, PerLabelMetric>;
  };
  notes: string[];
}
