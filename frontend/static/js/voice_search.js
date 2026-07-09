// Wires the mic button + language select to window.voiceSearcher (from voice_adapter.js)
(function () {
  function init() {
    const toggle = document.querySelector('[data-role="voice-search-toggle"]');
    const input  = document.querySelector('[data-role="voice-search-input"]');
    const lang   = document.querySelector('[data-role="voice-search-language"]');
    if (!toggle || !input) return;

    let active = null;

    toggle.addEventListener('click', () => {
      if (!window.voiceSearcher) { alert('Voice search is not available in this browser.'); return; }

      if (active) {
        window.voiceSearcher.stopSpeechToText(active);
        active = null;
        setListening(false);
        return;
      }

      setListening(true);
      const langCode = lang ? lang.value : 'en-US';

      active = window.voiceSearcher.startSpeechToText(
        (text) => { input.value = text; },
        () => {
          active = null;
          setListening(false);
          document.getElementById('searchBtn')?.click();
        },
        (err) => {
          active = null;
          setListening(false);
          console.error('Voice search error:', err);
        },
        langCode
      );
    });

    function setListening(on) {
      toggle.classList.toggle('listening', on);
      toggle.setAttribute('aria-label', on ? 'Stop voice search' : 'Start voice search');
      const icon = toggle.querySelector('i');
      if (icon) icon.className = on ? 'fas fa-stop' : 'fas fa-microphone';
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
