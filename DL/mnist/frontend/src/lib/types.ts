// Types mirroring the backend Pydantic schemas.

export type Difficulty = "easy" | "medium" | "hard";

export interface Category {
  name: string;
  slug: string;
  description: string;
  question_count: number;
  difficulty_range: string;
  icon: string;
}

export interface Question {
  id: string;
  title: string;
  prompt: string;
  category: string;
  difficulty: Difficulty;
  question_type: string;
  expected_digit_count: number;
  hint: string | null;
  image_path: string | null;
  display_order: number;
}

export interface QuestionSet {
  category: string | null;
  difficulty: string | null;
  mode: string;
  questions: Question[];
}

export interface Session {
  id: string;
  nickname: string | null;
  started_at: string;
  completed_at: string | null;
  total_score: number;
  total_questions: number;
  correct_answers: number;
  accuracy: number;
  completion_time: number | null;
  device_type: string | null;
  consent_status: boolean;
  leaderboard_eligible: boolean;
}

export interface Player {
  id: string;
  nickname: string | null;
  created_at: string;
  last_seen_at: string;
}

export interface PlayerStats {
  player: Player;
  sessions_played: number;
  completed_sessions: number;
  total_score: number;
  correct_answers: number;
  total_questions: number;
  accuracy: number;
  best_score: number;
  last_played_at: string | null;
}

export interface DigitPayload {
  position: number;
  image: string;
  canvas_width: number;
  canvas_height: number;
  input_method: string;
}

export interface DigitPrediction {
  position: number;
  sample_id: string | null;
  predicted_digit: number;
  confidence: number;
  distribution: number[] | null;
  stored: boolean;
}

export interface RecognizeResponse {
  question_id: string;
  provider: string;
  model_version: string;
  dev_stub: boolean;
  predictions: DigitPrediction[];
}

export interface AnswerResult {
  question_id: string;
  recognized_answer: string;
  confirmed_answer: string;
  is_correct: boolean;
  points_awarded: number;
  correct_answer: string;
  accepted_answers: string[];
  explanation: string;
  session_total_score: number;
  session_correct_answers: number;
  session_total_questions: number;
  accuracy: number;
}

export interface PublicStats {
  total_sessions: number;
  completed_sessions: number;
  total_questions_in_bank: number;
  total_samples: number;
  confirmed_samples: number;
  digit_distribution: Record<string, number>;
}

export interface ConfirmedDigit {
  sample_id: string | null;
  position: number;
  confirmed_label: number;
}

export interface QuestionResult {
  question_id: string;
  title: string;
  category: string;
  difficulty: Difficulty;
  confirmed_answer: string;
  is_correct: boolean;
  points_awarded: number;
  correct_answer: string;
  explanation: string;
  hint_used: boolean;
}

export interface SessionResults {
  session: Session;
  nickname: string | null;
  rank: number | null;
  results: QuestionResult[];
}

export interface LeaderboardEntry {
  rank: number;
  session_id: string;
  nickname: string | null;
  total_score: number;
  correct_answers: number;
  total_questions: number;
  completion_time: number | null;
  accuracy: number;
}

export interface Leaderboard {
  leaderboard_enabled: boolean;
  entries: LeaderboardEntry[];
}

// --------------------------------------------------------------------------- admin

export type SampleStatus = "pending" | "accepted" | "rejected" | "flagged" | "unverified";

export interface Sample {
  id: string;
  session_id: string;
  question_id: string;
  digit_position: number;
  original_image_url: string;
  processed_image_url: string;
  model_prediction: number | null;
  model_confidence: number | null;
  confirmed_label: number | null;
  label_source: string;
  model_version: string | null;
  device_type: string | null;
  input_method: string | null;
  canvas_width: number | null;
  canvas_height: number | null;
  sample_status: SampleStatus;
  consent_status: boolean;
  created_at: string;
}

export interface SampleList {
  total: number;
  items: Sample[];
}

export interface SampleAuditEntry {
  id: string;
  action: string;
  previous_status: string | null;
  new_status: string | null;
  previous_label: number | null;
  new_label: number | null;
  note: string | null;
  created_at: string;
}

export interface QuestionAdmin {
  id: string;
  title: string;
  prompt: string;
  category: string;
  difficulty: string;
  question_type: string;
  correct_answer: string;
  accepted_answers: string;
  expected_digit_count: number;
  explanation: string;
  hint: string | null;
  image_path: string | null;
  source_reference: string | null;
  is_active: boolean;
  display_order: number;
}

export interface CampaignSettings {
  participation_open: boolean;
  leaderboard_enabled: boolean;
  sample_target: number | null;
}

export interface QuestionCount {
  question_id: string;
  title: string;
  count: number;
}

export interface DailyCount {
  date: string;
  count: number;
}

export interface Dashboard {
  total_participants: number;
  completed_sessions: number;
  total_questions_answered: number;
  total_samples: number;
  confirmed_samples: number;
  unverified_samples: number;
  rejected_samples: number;
  average_score: number;
  completion_rate: number;
  samples_per_digit: Record<string, number>;
  samples_per_category: Record<string, number>;
  samples_per_question: QuestionCount[];
  device_distribution: Record<string, number>;
  input_method_distribution: Record<string, number>;
  daily_participation: DailyCount[];
  recognition_accuracy: number | null;
  model_provider: string;
  model_version: string;
  model_dev_stub: boolean;
}

export interface SampleFilters {
  digit?: number | null;
  status?: SampleStatus | null;
  question_id?: string | null;
  category?: string | null;
  limit?: number;
  offset?: number;
}
