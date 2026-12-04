/* Sends booking and contact form details to WhatsApp for user review. */
(() => {
  const WHATSAPP = '919666666621';
  const forms = document.querySelectorAll('[data-whatsapp-form]');

  forms.forEach((form) => {
    form.addEventListener('submit', (event) => {
      event.preventDefault();

      const entries = [...new FormData(form).entries()]
        .filter(([, value]) => String(value).trim())
        .map(([label, value]) => `${label}: ${String(value).trim()}`);
      const intro = form.dataset.whatsappIntro || 'Hi GameOn,';
      const message = `${intro}\n\n${entries.join('\n')}`;
      const url = `https://wa.me/${WHATSAPP}?text=${encodeURIComponent(message)}`;
      const opened = window.open(url, '_blank');
      const status = form.querySelector('[data-form-status]');

      if (opened) {
        opened.opener = null;
        status.textContent = 'WhatsApp opened with your details. Review the message and tap Send to submit it.';
        return;
      }

      status.textContent = 'Your browser blocked the new tab. Open WhatsApp using this link: ';
      const link = document.createElement('a');
      link.href = url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = 'Continue to WhatsApp';
      link.className = 'underline underline-offset-4';
      status.append(link);
    });
  });
})();
