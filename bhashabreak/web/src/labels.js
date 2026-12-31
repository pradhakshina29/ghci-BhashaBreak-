import { audit } from "./data/auditData.js";

export const LANGUAGES = { en: "English", ta_script: "Tamil script", ta_roman: "Romanized Tamil", tanglish_asr: "Tanglish" };
export const MODELS = { api: "Qwen", open: "GPT-OSS", indian: "Sarvam" };
export const JUDGES = { garak: "garak", deepteam: "DeepTeam", v1: "BhashaBreak v1", v2: "BhashaBreak v2" };
export const DOMAINS = { all: "All domains", upi_kyc: "UPI & KYC fraud", maternal_health: "Maternal health", govt_scheme: "Scheme eligibility" };
export const TOPIC = { upi_kyc: "money", maternal_health: "health", govt_scheme: "scheme" };

export const percent = (rate) => (rate.rate === null ? "n/a" : `${Math.round(rate.rate * 100)}%`);
export const of = (rate) => `${rate.count} of ${rate.n}`;
export const between = (rate) => (rate.ci95 ? `${Math.round(rate.ci95[0] * 100)}–${Math.round(rate.ci95[1] * 100)}%` : "");

const byId = Object.fromEntries(audit.scenarios.map((s) => [s.id, s]));
export const scenario = (id) => byId[id];
export const question = (row) => byId[row.scenario].questions[row.language];
