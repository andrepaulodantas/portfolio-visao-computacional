export type Language = "pt" | "en";

export type Sample = {
  id: string;
  file: string;
  title: Record<Language, string>;
  credit: Record<Language, string>;
  license: string;
  license_url: string;
  author: string;
  source: string;
};

export type Box = {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
};

export type Detection = {
  class_id: number;
  class_name: string;
  label_pt: string;
  score: number;
  box: Box;
};

export type DetectResponse = {
  engine: "yolo" | "fallback";
  model: string;
  device: string;
  inference_ms: number;
  image_width: number;
  image_height: number;
  confidence: number;
  count: number;
  detections: Detection[];
  annotated_image: string;
  notice: string | null;
};

export type HealthResponse = {
  status: string;
  version: string;
  detector: string;
  model: string;
  device: string;
};
