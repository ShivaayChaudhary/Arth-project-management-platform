const messages = {
  missing: "is required",
  string_too_short: "is too short",
  string_too_long: "is too long",
  int_parsing: "must be a whole number",
  greater_than: "must be greater than zero",
  greater_than_equal: "is below the minimum",
  less_than_equal: "is above the maximum",
  enum: "must be one of the listed options",
  json_invalid: "could not be read",
  value_error: "is invalid",
};

export function apiError(error) {
  if (!error.isAxiosError) return error.message || "The action could not be completed.";
  const body = error.response?.data?.error;
  if (!body) {
    return error.response ? "The server could not complete the request." :
      "Could not reach the server. Check your connection and try again.";
  }
  const details = body.details?.map(({ location, code }) => {
    const name = String(location.at(-1) ?? "Value").replaceAll("_", " ");
    return `${name.charAt(0).toUpperCase() + name.slice(1)} ${messages[code] ?? "is invalid"}.`;
  });
  return [body.message, ...new Set(details ?? [])].join(" ");
}
