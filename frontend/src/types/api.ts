/**
 * TypeScript types for AI Sourcer API integration.
 * These types mirror the Pydantic schemas from the backend.
 */

// ========================= ENUMS AND CONSTANTS =========================

export enum ToneType {
  FRIENDLY = 'friendly',
  FORMAL = 'formal',
  CASUAL = 'casual',
}

export enum ExperienceLevel {
  JUNIOR = 'junior',
  MID = 'mid',
  SENIOR = 'senior',
  LEAD = 'lead',
  EXECUTIVE = 'executive',
}

export enum CandidateStatus {
  SHORTLISTED = 'shortlisted',
  CONTACTED = 'contacted',
  RESPONDED = 'responded',
  REJECTED = 'rejected',
  HIRED = 'hired',
}

export enum MessageStatus {
  DRAFT = 'draft',
  APPROVED = 'approved',
  SENT = 'sent',
}

// ========================= JOB DESCRIPTION PARSING =========================

export interface JDParseIn {
  job_description: string;
  company_override?: string;
  location_override?: string;
}

export interface JDParseOut {
  job_id: string;
  title: string;
  company_name?: string;
  location?: string;
  skills: string[];
  must_have: string[];
  nice_to_have: string[];
  experience_level?: ExperienceLevel;
  remote_ok: boolean;
  confidence_score: number;
  created_at: string;
}

// ========================= CANDIDATE SEARCH =========================

export interface CandidateSearchIn {
  skills: string[];
  location?: string;
  experience_level?: ExperienceLevel;
  max_results: number;
  platforms: string[];
  min_score: number;
  exclude_contacted: boolean;
}

export interface CandidateProfile {
  id: string;
  name: string;
  headline?: string;
  location?: string;
  email?: string;
  skill_matches: string[];
  all_skills: string[];
  score: number;
  relevance_score?: number;
  sources: string[];
  source_urls: Record<string, string>;
  extra_data: Record<string, any>;
  contacted: boolean;
  contact_method?: string;
  shortlisted: boolean;
  created_at: string;
  updated_at?: string;
}

export interface CandidateSearchOut {
  candidates: CandidateProfile[];
  total_found: number;
  search_metadata: Record<string, any>;
  platform_results: Record<string, number>;
}

// ========================= OUTREACH MESSAGES =========================

export interface OutreachIn {
  tone: ToneType;
  extra_notes?: string;
  include_company_info: boolean;
  include_role_details: boolean;
  include_skill_matches: boolean;
  template_preference?: string;
  personalization_level: 'low' | 'medium' | 'high';
}

export interface OutreachOut {
  message_id: string;
  candidate_id: string;
  subject?: string;
  content: string;
  tone_used: ToneType;
  ai_model: string;
  generation_time: number;
  is_customized: boolean;
  confidence_score: number;
  status: MessageStatus;
  created_at: string;
}

// ========================= SHORTLIST MANAGEMENT =========================

export interface ShortlistIn {
  candidate_ids: string[];
  priority: number;
  notes?: string;
  recruiter_score?: number;
}

export interface ShortlistOut {
  shortlisted_count: number;
  candidate_ids: string[];
  created_at: string;
}

// ========================= ERROR RESPONSES =========================

export interface ErrorDetail {
  code: string;
  message: string;
  field?: string;
  details?: Record<string, any>;
}

export interface ErrorResponse {
  error: string;
  message: string;
  details?: ErrorDetail[];
  request_id?: string;
  timestamp: string;
}

// ========================= HEALTH AND STATUS =========================

export interface HealthCheck {
  status: 'healthy' | 'degraded' | 'unhealthy';
  version: string;
  timestamp: string;
  database: boolean;
  external_apis: Record<string, boolean>;
  response_time_ms?: number;
  uptime_seconds?: number;
}

// ========================= UI-SPECIFIC TYPES =========================

export interface Job {
  id: string;
  title: string;
  company_name?: string;
  location?: string;
  skills: string[];
  must_have: string[];
  nice_to_have: string[];
  experience_level?: ExperienceLevel;
  remote_ok: boolean;
  status: 'parsed' | 'searching' | 'completed' | 'error';
  created_at: string;
  updated_at?: string;
  candidate_count?: number;
  shortlisted_count?: number;
}

export interface SearchProgress {
  platform: string;
  status: 'pending' | 'searching' | 'completed' | 'error';
  candidates_found: number;
  error_message?: string;
}

export interface DashboardStats {
  total_jobs: number;
  total_candidates: number;
  shortlisted_candidates: number;
  messages_sent: number;
  response_rate: number;
  avg_candidate_score: number;
}

// ========================= API RESPONSE WRAPPERS =========================

export interface ApiResponse<T = any> {
  data?: T;
  error?: ErrorResponse;
  loading?: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

// ========================= FORM TYPES =========================

export interface JobDescriptionForm {
  job_description: string;
  company_override?: string;
  location_override?: string;
}

export interface CandidateSearchForm {
  skills: string[];
  location?: string;
  experience_level?: ExperienceLevel;
  max_results: number;
  platforms: string[];
  min_score: number;
  exclude_contacted: boolean;
}

export interface OutreachMessageForm {
  tone: ToneType;
  extra_notes?: string;
  include_company_info: boolean;
  include_role_details: boolean;
  include_skill_matches: boolean;
  personalization_level: 'low' | 'medium' | 'high';
}

// ========================= COMPONENT PROPS =========================

export interface CandidateCardProps {
  candidate: CandidateProfile;
  onShortlist: (candidateId: string) => void;
  onGenerateMessage: (candidateId: string) => void;
  onViewProfile: (candidateId: string) => void;
  isShortlisted: boolean;
  isGeneratingMessage: boolean;
}

export interface JobCardProps {
  job: Job;
  onView: (jobId: string) => void;
  onEdit: (jobId: string) => void;
  onDelete: (jobId: string) => void;
  onSearchCandidates: (jobId: string) => void;
}

export interface MessagePreviewProps {
  message: OutreachOut;
  candidate: CandidateProfile;
  onEdit: (messageId: string) => void;
  onSend: (messageId: string) => void;
  onDiscard: (messageId: string) => void;
}

// ========================= UTILITY TYPES =========================

export type Platform = 'github' | 'stackoverflow' | 'kaggle' | 'xray';

export type SortField = 'score' | 'name' | 'created_at' | 'skill_matches';
export type SortOrder = 'asc' | 'desc';

export interface SortConfig {
  field: SortField;
  order: SortOrder;
}

export interface FilterConfig {
  platforms?: Platform[];
  min_score?: number;
  skills?: string[];
  location?: string;
  contacted?: boolean;
  shortlisted?: boolean;
}

// ========================= SUPABASE TYPES =========================

export interface User {
  id: string;
  email?: string;
  user_metadata?: {
    name?: string;
    avatar_url?: string;
  };
  app_metadata?: {
    roles?: string[];
  };
  created_at: string;
  last_sign_in_at?: string;
}

export interface Session {
  access_token: string;
  refresh_token: string;
  expires_at?: number;
  user: User;
}