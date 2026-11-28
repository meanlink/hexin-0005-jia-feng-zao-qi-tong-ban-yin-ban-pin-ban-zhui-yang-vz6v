import { api, pollJob } from "../ui.js";

const platePath = code => "/plates/" + encodeURIComponent(code);
const bookPath = code => "/binders/" + encodeURIComponent(code);
const post = body => ({method: "POST", body});

export const pressApi = {
  plates: () => api("/plates"),
  samples: code => api(platePath(code) + "/impressions"),
  addPlate: form => api("/plates", post(form)),
  addSample: (code, form) => api(platePath(code) + "/impressions", post(form)),
  group: async code => pollJob((await api(platePath(code) + "/density", post())).job_id),
  reassign: (plate, sample, form) => api(
    platePath(plate) + "/impressions/" + encodeURIComponent(sample) + "/reassign", post(form)),
  books: () => api("/binders"),
  book: code => api(bookPath(code)),
  addBook: form => api("/binders", post(form)),
  reserve: (code, form) => api(bookPath(code) + "/entries", post(form)),
  remove: (book, plate) => api(bookPath(book) + "/entries/" + encodeURIComponent(plate), {method: "DELETE"}),
  issue: code => api(bookPath(code) + "/issue", post()),
  handover: code => api("/handover/" + encodeURIComponent(code)),
};
