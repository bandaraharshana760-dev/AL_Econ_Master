(function () {
  async function loadExamAlerts() {
    try {
      const res = await fetch('./output/exam_alerts.json?t=' + Date.now());
      if (!res.ok) return;
      const data = await res.json();
      if (!data.alerts || data.alerts.length === 0) return;

      const latest = data.alerts[0];
      const dismissedKey = 'al_econ_dismissed_alert_' + latest.link;
      if (localStorage.getItem(dismissedKey)) return;

      // Alert Banner එක නිර්මාණය කිරීම
      const banner = document.createElement('div');
      banner.id = 'exam-alert-plugin-banner';
      banner.style.cssText = `
        position: fixed;
        top: 12px;
        left: 50%;
        transform: translateX(-50%);
        width: calc(100% - 24px);
        max-width: 480px;
        background: #1e293b;
        border: 1px solid #f59e0b;
        color: #f8fafc;
        padding: 12px 14px;
        border-radius: 12px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.4);
        z-index: 9999;
        font-family: system-ui, -apple-system, sans-serif;
        display: flex;
        align-items: flex-start;
        gap: 10px;
      `;

      banner.innerHTML = `
        <div style="font-size: 20px;">🚨</div>
        <div style="flex: 1; min-width: 0;">
          <div style="font-size: 11px; color: #f59e0b; font-weight: 700; margin-bottom: 2px;">
            2027 A/L EXAM ALERT • ${latest.date || ''}
          </div>
          <a href="${latest.link}" target="_blank" style="color: #fff; font-size: 13px; text-decoration: none; display: block; line-height: 1.4;">
            ${latest.title}
          </a>
        </div>
        <button id="close-alert-banner" style="background: none; border: none; color: #94a3b8; font-size: 18px; cursor: pointer; padding: 0 4px;">×</button>
      `;

      document.body.appendChild(banner);

      document.getElementById('close-alert-banner').onclick = () => {
        localStorage.setItem(dismissedKey, '1');
        banner.remove();
      };
    } catch (e) {
      console.warn('Exam alerts plugin skipped:', e);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadExamAlerts);
  } else {
    loadExamAlerts();
  }
})();
