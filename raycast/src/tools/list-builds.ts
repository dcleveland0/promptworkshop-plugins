import { apiRequest } from "../api";

export default async function () {
  return apiRequest("/api/v1/packages");
}
