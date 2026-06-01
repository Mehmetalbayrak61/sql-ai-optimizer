"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Lang = "en" | "tr";

const translations = {
  en: {
    // Header
    appTitle: "AI SQL Optimizer",
    appSubtitle: "MSSQL tuning cockpit",
    rulesFirst: "Rules first",
    rulesCount: "9 checks",
    aiModel: "AI model",
    authReady: "Auth ready",
    authValue: "Workspace",

    // SQL Workspace
    sqlWorkspace: "SQL Workspace",
    sqlWorkspaceDesc: "Deterministic MSSQL checks run before AI optimization.",
    sqlDialectLabel: "SQL dialect",
    analyzeBtn: "Analyze",
    schemaContext: "Schema Context",
    schemaPlaceholder: "Tables, indexes, row counts, known execution-plan details...",

    // Analysis failed
    analysisFailed: "Analysis failed",

    // Recent Analyses
    recentAnalyses: "Recent Analyses",
    noAnalysesYet: "No saved analyses yet. Run a SQL analysis and it will appear here.",
    issuesSuffix: "issues",

    // Analysis Flow
    analysisFlow: "Analysis Flow",
    ruleEngine: "Rule Engine",
    ruleEngineDesc: "Deterministic MSSQL patterns",
    aiAnalysis: "AI Analysis",
    aiAnalysisDesc: "Context-aware tuning insights",
    optimization: "Optimization",
    optimizationDesc: "Clean rewrite and impact",

    // Tabs
    tabOverview: "Overview",
    tabIssues: "Issues",
    tabSql: "Optimized SQL",

    // Performance Score
    performanceScore: "Performance Score",

    // Estimated Gain
    estimatedGain: "Estimated Gain",
    gainPlaceholder: "Estimated impact will appear after analysis.",

    // Analysis Summary
    analysisSummary: "Analysis Summary",
    summaryPlaceholder: "Submit a query to receive deterministic checks and AI-assisted MSSQL tuning guidance.",
    summaryLoading: "Analyzing query plan risks, predicates, and rewrite options...",
    collapse: "Collapse",
    expand: "Expand",

    // Triggered Rules
    triggeredRules: "Triggered Rules",
    noRulesFired: "No deterministic rules have fired yet. Run an analysis to see the rule engine output.",

    // Detected Issues
    detectedIssues: "Detected Issues",
    detected: "detected",
    noIssues: "No issues detected. Run an analysis to see results.",

    // Issue severity labels
    severityInfo: "Info",
    severityLow: "Low",
    severityMedium: "Medium",
    severityHigh: "High",
    severityCritical: "Critical",
    confidence: "confidence",

    // Optimized SQL
    optimizedSql: "Optimized SQL",
    optimizedSqlPlaceholder: "Run an analysis to generate an optimized query.",
    copy: "Copy",
    copied: "Copied",

    // Execution Plan
    executionPlan: "Execution Plan",
    uploadSqlplan: "Upload .sqlplan file",
    analyzingSqlplan: "Analyzing .sqlplan...",
    sqlplanDesc: "XML execution plans up to 5 MB are parsed before AI analysis.",
    removePlan: "Remove",
    planSummary: "Plan Summary",
    planScore: "Plan Score",
    detectedPlanOperators: "Detected plan operators",
    errorSqlplanExtension: "Upload a SQL Server execution plan with the .sqlplan extension.",
    errorSqlplanSize: "Execution plans larger than 5 MB are not supported.",
    errorSqlplanAnalyze: "Unable to analyze the execution plan.",
  },

  tr: {
    // Header
    appTitle: "AI SQL Optimizer",
    appSubtitle: "MSSQL ayar merkezi",
    rulesFirst: "Önce kurallar",
    rulesCount: "9 kontrol",
    aiModel: "AI modeli",
    authReady: "Kimlik doğrulama",
    authValue: "Çalışma Alanı",

    // SQL Workspace
    sqlWorkspace: "SQL Çalışma Alanı",
    sqlWorkspaceDesc: "Deterministik MSSQL kontrolleri AI optimizasyonundan önce çalışır.",
    sqlDialectLabel: "SQL diyalekti",
    analyzeBtn: "Analiz Et",
    schemaContext: "Şema Bağlamı",
    schemaPlaceholder: "Tablolar, indeksler, satır sayıları, çalıştırma planı detayları...",

    // Analysis failed
    analysisFailed: "Analiz başarısız",

    // Recent Analyses
    recentAnalyses: "Son Analizler",
    noAnalysesYet: "Henüz kayıtlı analiz yok. Bir SQL analizi çalıştırın ve burada görünsün.",
    issuesSuffix: "sorun",

    // Analysis Flow
    analysisFlow: "Analiz Akışı",
    ruleEngine: "Kural Motoru",
    ruleEngineDesc: "Deterministik MSSQL desenleri",
    aiAnalysis: "AI Analizi",
    aiAnalysisDesc: "Bağlam-duyarlı iyileştirme önerileri",
    optimization: "Optimizasyon",
    optimizationDesc: "Temiz yeniden yazma ve etki",

    // Tabs
    tabOverview: "Genel Bakış",
    tabIssues: "Sorunlar",
    tabSql: "Optimize SQL",

    // Performance Score
    performanceScore: "Performans Skoru",

    // Estimated Gain
    estimatedGain: "Tahmini Kazanım",
    gainPlaceholder: "Tahmini etki analizden sonra görünecek.",

    // Analysis Summary
    analysisSummary: "Analiz Özeti",
    summaryPlaceholder: "Deterministik kontroller ve AI destekli MSSQL iyileştirme rehberi için sorgu gönderin.",
    summaryLoading: "Sorgu planı riskleri, koşullar ve yeniden yazma seçenekleri analiz ediliyor...",
    collapse: "Daralt",
    expand: "Genişlet",

    // Triggered Rules
    triggeredRules: "Tetiklenen Kurallar",
    noRulesFired: "Henüz deterministik kural tetiklenmedi. Kural motoru çıktısını görmek için analiz çalıştırın.",

    // Detected Issues
    detectedIssues: "Tespit Edilen Sorunlar",
    detected: "tespit edildi",
    noIssues: "Sorun tespit edilmedi. Sonuçları görmek için analiz çalıştırın.",

    // Issue severity labels
    severityInfo: "Bilgi",
    severityLow: "Düşük",
    severityMedium: "Orta",
    severityHigh: "Yüksek",
    severityCritical: "Kritik",
    confidence: "güven",

    // Optimized SQL
    optimizedSql: "Optimize Edilmiş SQL",
    optimizedSqlPlaceholder: "Optimize edilmiş sorgu oluşturmak için analiz çalıştırın.",
    copy: "Kopyala",
    copied: "Kopyalandı",

    // Execution Plan
    executionPlan: "Çalıştırma Planı",
    uploadSqlplan: ".sqlplan dosyası yükle",
    analyzingSqlplan: ".sqlplan analiz ediliyor...",
    sqlplanDesc: "5 MB'a kadar XML çalıştırma planları AI analizinden önce işlenir.",
    removePlan: "Kaldır",
    planSummary: "Plan Özeti",
    planScore: "Plan Skoru",
    detectedPlanOperators: "Tespit edilen plan operatörleri",
    errorSqlplanExtension: ".sqlplan uzantılı bir SQL Server çalıştırma planı yükleyin.",
    errorSqlplanSize: "5 MB'dan büyük çalıştırma planları desteklenmiyor.",
    errorSqlplanAnalyze: "Çalıştırma planı analiz edilemedi.",
  },
} as const;

export type TranslationKey = keyof (typeof translations)["en"];

type LangContextValue = { lang: Lang; setLang: (lang: Lang) => void };
const LangContext = createContext<LangContextValue>({ lang: "tr", setLang: () => {} });

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>("tr");

  useEffect(() => {
    const stored = localStorage.getItem("lang") as Lang | null;
    if (stored === "en" || stored === "tr") setLangState(stored);
  }, []);

  function setLang(next: Lang) {
    setLangState(next);
    localStorage.setItem("lang", next);
  }

  return <LangContext.Provider value={{ lang, setLang }}>{children}</LangContext.Provider>;
}

export function useLang() {
  return useContext(LangContext);
}

export function useT() {
  const { lang } = useLang();
  return (key: TranslationKey) => translations[lang][key];
}
