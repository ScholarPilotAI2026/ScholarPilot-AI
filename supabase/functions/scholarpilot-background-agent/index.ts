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
  if (!agentSecret || req.headers.get("x-agent-secret") !== agentSecret) {
    return new Response(JSON.stringify({ error: "Unauthorized agent trigger" }), {
      status: 401, headers: { ...cors, "Content-Type": "application/json" },
    });
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL")!;
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
  const tavilyKey = Deno.env.get("TAVILY_API_KEY")!;
  const openaiKey = Deno.env.get("OPENAI_API_KEY") ?? "";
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
    const profiles = await rest("profiles?select=user_id,full_name,country,residence,current_education,study_level,field_of_study,grades,grades_type,graduation_year,destinations,budget,language_test,language_scores,experience,goals,constraints");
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
      let summary = "";
      if (openaiKey && matches.length) {
        try {
          const ai = await fetch("https://api.openai.com/v1/responses", {
            method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${openaiKey}` },
            body: JSON.stringify({ model: "gpt-4.1-mini", input: [
              { role: "system", content: "Analyze scholarship web results against the student profile. Be cautious: only describe a likely match, do not assert eligibility or deadlines unless source text clearly confirms. Return a short readable digest, point out missing verification, and recommend official link review." },
              { role: "user", content: JSON.stringify({ profile, results: matches }) },
            ] }),
          });
          if (ai.ok) {
            const a = await ai.json();
            summary = (a.output ?? []).flatMap((o: any) => o.content ?? []).filter((c: any) => c.type === "output_text").map((c: any) => c.text).join("\n");
          }
        } catch (_) { /* AI summary is optional; preserve source-based results. */ }
      }
      for (const r of matches) {
        const existing = await rest(`opportunities?user_id=eq.${profile.user_id}&source_url=eq.${encodeURIComponent(r.url)}&select=id`);
        if (existing?.length) continue;
        const detail = [r.content, summary ? "\nProfile matching notes: " + summary : "", "\nAutomated discovery only. Confirm eligibility, deadline and details on the official provider page."].join("\n");
        await rest("opportunities", { method: "POST", headers: { Prefer: "return=minimal" }, body: JSON.stringify({
          user_id: profile.user_id, title: r.title, details: detail, status: "New match", source_url: r.url, saved_at: new Date().toISOString()
        }) });
        resultsAdded++;
      }
      if (matches.length) {
        await rest("notifications", { method: "POST", headers: { Prefer: "return=minimal" }, body: JSON.stringify({
          user_id: profile.user_id, title: `ScholarPilot found ${matches.length} new web leads`,
          message: `Background scholarship discovery ran for ${profile.study_level} in ${profile.field_of_study}. ${summary || "New sourced opportunities were added to your saved opportunities."} These are leads, not confirmed eligibility. Open the app and verify official sources before approving an application.`,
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
