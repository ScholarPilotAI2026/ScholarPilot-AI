import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-agent-secret",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return new Response("POST only", { status: 405, headers: cors });

  const agentSecret = Deno.env.get("SCHOLARPILOT_AGENT_SECRET") ?? "";
  const supabaseUrl = Deno.env.get("SUPABASE_URL") ?? "";
  const legacyServiceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  const secretKeysJson = Deno.env.get("SUPABASE_SECRET_KEYS") ?? "";
  let modernSecretKey = "";
  try { modernSecretKey = JSON.parse(secretKeysJson)?.default ?? ""; } catch (_) { /* legacy key fallback */ }
  const serviceKey = legacyServiceKey || modernSecretKey;
  const tavilyKey = Deno.env.get("TAVILY_API_KEY") ?? "";
  const openaiKey = Deno.env.get("OPENAI_API_KEY") ?? "";

  // Accept either a configured server secret or a verified signed-in Supabase user.
  // User-triggered searches are limited to that user's profile and records.
  let authorizedUserId: string | null = null;
  const secretMatches = !!agentSecret && req.headers.get("x-agent-secret") === agentSecret;
  if (!secretMatches) {
    const bearer = req.headers.get("authorization") ?? "";
    const anonKey = req.headers.get("apikey") ?? "";
    if (!supabaseUrl || !bearer.startsWith("Bearer ") || !anonKey) {
      return new Response(JSON.stringify({ error: "Please sign in again to authorize this agent run." }), {
        status: 401, headers: { ...cors, "Content-Type": "application/json" },
      });
    }
    const authResponse = await fetch(`${supabaseUrl}/auth/v1/user`, { headers: { apikey: anonKey, Authorization: bearer } });
    if (!authResponse.ok) {
      return new Response(JSON.stringify({ error: "Your login session is invalid or expired. Sign out and sign in again." }), {
        status: 401, headers: { ...cors, "Content-Type": "application/json" },
      });
    }
    const authUser = await authResponse.json();
    authorizedUserId = authUser.id ?? null;
    if (!authorizedUserId) {
      return new Response(JSON.stringify({ error: "Could not identify your signed-in account." }), {
        status: 401, headers: { ...cors, "Content-Type": "application/json" },
      });
    }
  }

  if (!supabaseUrl || !serviceKey || !tavilyKey) {
    const missing = [!supabaseUrl && "SUPABASE_URL", !serviceKey && "Supabase server secret key (SUPABASE_SERVICE_ROLE_KEY or SUPABASE_SECRET_KEYS.default)", !tavilyKey && "TAVILY_API_KEY"].filter(Boolean);
    return new Response(JSON.stringify({ error: "Missing required Edge Function configuration: " + missing.join(", ") + ". Add the missing values in Supabase Dashboard → Edge Functions → Secrets." }), {
      status: 500, headers: { ...cors, "Content-Type": "application/json" },
    });
  }
  if (!supabaseUrl || !serviceKey || !tavilyKey) {
    return new Response(JSON.stringify({ error: "Missing Supabase service-role, Tavily, or URL environment configuration." }), {
      status: 500, headers: { ...cors, "Content-Type": "application/json" },
    });
  }

  const headers = { apikey: serviceKey, Authorization: `Bearer ${serviceKey}`, "Content-Type": "application/json" };
  const rest = async (path: string, init: RequestInit = {}) => {
    const response = await fetch(`${supabaseUrl}/rest/v1/${path}`, { ...init, headers: { ...headers, ...(init.headers ?? {}) } });
    const body = await response.text();
    if (!response.ok) throw new Error(`Supabase ${response.status}: ${body}`);
    return body ? JSON.parse(body) : null;
  };

  try {
    const profileSelect = "select=user_id,full_name,country,residence,current_education,study_level,field_of_study,grades,grades_type,graduation_year,destinations,budget,language_test,language_scores,experience,goals,constraints";
    const profiles = await rest(`profiles?${profileSelect}${authorizedUserId ? "&user_id=eq." + encodeURIComponent(authorizedUserId) : ""}`);
    let usersProcessed = 0, resultsAdded = 0, alertsSent = 0;
    for (const profile of (profiles ?? [])) {
      if (!profile.user_id || !profile.study_level || !profile.field_of_study) continue;
      const destinations = profile.destinations || "worldwide";
      const q = `current ${profile.budget || "funded"} scholarships and university grants ${profile.study_level} ${profile.field_of_study}, applicants from ${profile.country || profile.residence || "any country"}, destination ${destinations}, eligibility deadline official source`;
      const tv = await fetch("https://api.tavily.com/search", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_key: tavilyKey, query: q, search_depth: "advanced", max_results: 10, include_answer: true }),
      });
      if (!tv.ok) continue;
      const data = await tv.json();
      const matches = (data.results ?? []).filter((r: any) => r.url && r.title && r.content);
      // Actively locate the provider's own page for each lead, then extract page text.
      const researchedMatches = await Promise.all(matches.map(async (r: any, index: number) => {
        let officialResults: any[] = [];
        try {
          const verify = await fetch("https://api.tavily.com/search", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ api_key: tavilyKey, query: `"${r.title}" official scholarship eligibility requirements deadline university provider`, search_depth: "advanced", max_results: 4, include_answer: false }),
          });
          if (verify.ok) {
            const verifyData = await verify.json();
            officialResults = (verifyData.results ?? []).filter((x: any) => x.url && x.content).slice(0, 4);
          }
        } catch (_) { /* retain original evidence */ }
        return { ...r, _index: index, _official_results: officialResults };
      }));
      const urlsToExtract = [...new Set(researchedMatches.flatMap((r: any) => [r.url, ...(r._official_results ?? []).map((x: any) => x.url)]))].slice(0, 40);
      const extractedByUrl: Record<string, string> = {};
      if (urlsToExtract.length) {
        try {
          const extraction = await fetch("https://api.tavily.com/extract", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ api_key: tavilyKey, urls: urlsToExtract, extract_depth: "advanced" }),
          });
          if (extraction.ok) {
            const extracted = await extraction.json();
            for (const item of (extracted.results ?? [])) {
              if (item.url && item.raw_content) extractedByUrl[item.url] = String(item.raw_content).slice(0, 14000);
            }
          }
        } catch (_) { /* missing extraction is disclosed to the assessor */ }
      }
      const evidenceMatches = researchedMatches.map((r: any) => ({
        title: r.title, url: r.url, search_snippet: r.content,
        page_text: extractedByUrl[r.url] ?? "",
        provider_pages: (r._official_results ?? []).map((x: any) => ({
          title: x.title, url: x.url, search_snippet: x.content,
          page_text: extractedByUrl[x.url] ?? ""
        }))
      }));
      // Assess every result using extracted provider-page evidence; refresh existing rows too.
      let assessments: any[] = [];
      let assessmentError = "";
      if (openaiKey && matches.length) {
        try {
          const ai = await fetch("https://api.openai.com/v1/responses", {
            method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${openaiKey}` },
            body: JSON.stringify({ model: "gpt-4.1-mini", input: [
              { role: "system", content: `You are a cautious university admissions eligibility assessor. Assess EACH result separately against the student's profile. Return ONLY a valid JSON array, one item per input result, in the same order. Each item must have: index (0-based), status (exactly one of "Likely eligible", "Needs verification", "Likely not eligible"), reasons (array of short evidence-based reasons), missing_information (array), and next_step (short instruction). Never assume requirements not in the source. Use provider/university pages and extracted page text as primary evidence; secondary articles may help locate provider pages but cannot alone confirm current requirements. Do not automatically mark a result Needs verification merely because the original result is an aggregator if a matching official provider page was found and its criteria were extracted. Return Likely eligible when official evidence confirms the profile meets every published mandatory criterion. Return Likely not eligible when official evidence clearly conflicts with a mandatory criterion. Use Needs verification only when a material requirement, current deadline, source authenticity, or profile fact cannot be established. State the exact missing facts and what evidence was checked. A likely match is not an admission guarantee. Compare qualification/degree level, grades, field, nationality, destination, language requirements and any age/experience conditions only when stated in the source. Do not invent age; profile does not contain a date of birth. ` },
              { role: "user", content: JSON.stringify({ student_profile: profile, results: evidenceMatches.map((r: any, index: number) => ({ index, ...r })) }) },
            ] }),
          });
          if (ai.ok) {
            const a = await ai.json();
            const raw = (a.output ?? []).flatMap((o: any) => o.content ?? []).filter((c: any) => c.type === "output_text").map((c: any) => c.text).join("\n").trim();
            const cleaned = raw.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "");
            const parsed = JSON.parse(cleaned);
            if (Array.isArray(parsed)) assessments = parsed;
            else assessmentError = "AI returned an unexpected assessment format.";
          } else {
            const errorBody = await ai.text();
            let providerMessage = "";
            let providerCode = "";
            try {
              const parsedError = JSON.parse(errorBody);
              providerMessage = String(parsedError?.error?.message ?? parsedError?.message ?? "");
              providerCode = String(parsedError?.error?.code ?? parsedError?.error?.type ?? "");
            } catch (_) {
              providerMessage = errorBody.slice(0, 400);
            }
            if (ai.status === 429 && /insufficient_quota|billing|quota/i.test(providerCode + " " + providerMessage)) {
              assessmentError = "OpenAI API quota or billing limit reached. Add available API credit or enable billing for the API project used by this key, then rerun eligibility assessment.";
            } else if (ai.status === 429) {
              assessmentError = "OpenAI rate limit reached. Wait briefly and rerun eligibility assessment. " + providerMessage.slice(0, 300);
            } else {
              assessmentError = `Eligibility assessment service returned HTTP ${ai.status}. ${providerMessage.slice(0, 300)}`;
            }
          }
        } catch (e) {
          assessmentError = "Automatic assessment could not be completed for this search.";
        }
      } else {
        assessmentError = "OPENAI_API_KEY is not configured in Supabase Edge Function secrets.";
      }

      let likelyEligible = 0, needsVerification = 0, likelyNotEligible = 0;
      for (let i = 0; i < matches.length; i++) {
        const r = matches[i];
        const assessment = assessments.find((x: any) => Number(x.index) === i) ?? assessments[i];
        const validStatuses = ["Likely eligible", "Needs verification", "Likely not eligible"];
        const status = assessment && validStatuses.includes(assessment.status) ? assessment.status : "Needs verification";
        if (status === "Likely eligible") likelyEligible++;
        else if (status === "Likely not eligible") likelyNotEligible++;
        else needsVerification++;
        const reasons = Array.isArray(assessment?.reasons) ? assessment.reasons : [];
        const missing = Array.isArray(assessment?.missing_information) ? assessment.missing_information : [];
        const eligibilityText = [
          "AUTOMATIC ELIGIBILITY REVIEW: " + status,
          assessmentError ? "Assessment note: " + assessmentError : "",
          reasons.length ? "Reasons: " + reasons.join("; ") : "Reasons: Source/profile evidence was insufficient for a reliable decision.",
          missing.length ? "Still need to verify: " + missing.join("; ") : "",
          assessment?.next_step ? "Next step: " + assessment.next_step : "Next step: Open the provider's official page and confirm current requirements.",
          "This is an AI screening result, not an admission decision or guarantee. Verify requirements and deadlines with the official provider."
        ].filter(Boolean).join("\n");
        const detail = [r.content, eligibilityText].filter(Boolean).join("\n\n");
        const existing = await rest(`opportunities?user_id=eq.${profile.user_id}&source_url=eq.${encodeURIComponent(r.url)}&select=id`);
        if (existing?.length) {
          await rest(`opportunities?id=eq.${existing[0].id}&user_id=eq.${profile.user_id}`, {
            method: "PATCH", headers: { Prefer: "return=minimal" },
            body: JSON.stringify({ title: r.title, details: detail })
          });
        } else {
          await rest("opportunities", { method: "POST", headers: { Prefer: "return=minimal" }, body: JSON.stringify({
            user_id: profile.user_id, title: r.title, details: detail, status: "New match", source_url: r.url, saved_at: new Date().toISOString()
          }) });
          resultsAdded++;
        }
      }
      if (matches.length) {
        await rest("notifications", { method: "POST", headers: { Prefer: "return=minimal" }, body: JSON.stringify({
          user_id: profile.user_id, title: `ScholarPilot found ${matches.length} new web leads`,
          message: `ScholarPilot reviewed ${matches.length} opportunities against your saved profile. Likely eligible: ${likelyEligible}. Needs verification: ${needsVerification}. Likely not eligible: ${likelyNotEligible}. Open My Scholarships to read each result's reasons and missing requirements. ${assessmentError ? "Note: " + assessmentError : ""} AI screening is not an admission guarantee; confirm every requirement on the official provider website.`,
          kind: "background_match", is_read: false, created_at: new Date().toISOString()
        }) });
        alertsSent++;
      }
      usersProcessed++;
    }
    return new Response(JSON.stringify({ ok: true, users_processed: usersProcessed, new_opportunities: resultsAdded, alerts_sent: alertsSent }), {
      headers: { ...cors, "Content-Type": "application/json" },
    });
  } catch (error) {
    return new Response(JSON.stringify({ error: String(error) }), { status: 500, headers: { ...cors, "Content-Type": "application/json" } });
  }
});
