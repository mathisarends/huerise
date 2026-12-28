export type InternalServerProblem = {
  code: "internal_error";
  detail?: string;
  instance?: string;
  status: 500;
  title: string;
  type: "urn:fastapi-canon:problem/internal_error";
  [key: string]: unknown;
};
