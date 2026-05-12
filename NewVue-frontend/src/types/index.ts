export interface Template {
  id: string;
  name: string;
}

export interface FieldPrompt {
  field_name: string;
  prompt_text: string;
  current_value: string;
  is_complete: boolean;
}

export interface MediaRecorderState {
  stop: () => void;
  pause: () => void;
  resume: () => void;
  stream: MediaStream;
}

export interface NextFieldResponse {
  current_field: string | null;
  fields_remaining: number;
}
