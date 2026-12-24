(() => {
  const $ = (id) => document.getElementById(id);
  const formatDuration = (seconds) => {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return days ? days + "d " + hours + "h" : hours ? hours + "h " + minutes + "m" : minutes + "m";
  };
  async function refresh() {
    try {
      const response = await fetch("/api/status", { cache: "no-store" });
      if (!response.ok) throw new Error("Status endpoint returned " + response.status);
      const data = await response.json();
      const ready = data.ready === true;
      $("status-dot").className = "dot " + (ready ? "good" : "bad");
      $("service-status").textContent = ready ? "Operational" : "Starting / reconnecting";
      $("discord-pill").className = "pill " + (ready ? "good" : "bad");
      $("discord-pill").textContent = ready ? "Connected" : "Not connected";
      $("discord-user").textContent = data.user || "Waiting for Discord";
      $("guild-count").textContent = data.guild_count || 0;
      $("uptime").textContent = formatDuration(data.uptime_seconds || 0);
      $("primary-model").textContent = data.gemini_model || "—";
      $("selected-model").textContent = data.last_successful_model || "No successful request yet";
      $("provider-pill").textContent = data.last_successful_model ? "Last success" : "Not used yet";
      $("provider-pill").className = "pill " + (data.last_successful_model ? "good" : "");
      $("requests").textContent = data.ai_requests || 0;
      $("failures").textContent = data.ai_failures || 0;
      $("active").textContent = data.active_requests || 0;
      $("conversations").textContent = data.active_conversations || 0;
      $("gemini-fallbacks").textContent = data.gemini_fallback_count || 0;
      $("groq-fallbacks").textContent = data.groq_fallback_count || 0;
      const models = [data.gemini_model].concat(data.gemini_fallback_models || []);
      models.push(data.groq_configured ? "Groq (" + data.groq_model + ")" : "Groq not configured");
      $("fallback-chain").textContent = models.filter(Boolean).join(" → ");
      $("error").hidden = !data.last_error;
      $("error").textContent = data.last_error || "";
      $("last-updated").textContent = "Updated " + new Date().toLocaleTimeString();
    } catch (error) {
      $("status-dot").className = "dot bad";
      $("service-status").textContent = "Status unavailable";
      $("last-updated").textContent = error.message;
    }
  }
  refresh();
  window.setInterval(refresh, 10000);
})();
