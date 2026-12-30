
// Shared client-side helpers. Forms use standard POST requests; Flask performs validation and persistence.
document.querySelectorAll("form").forEach(form => {
  form.addEventListener("submit", () => {
    const button = form.querySelector('button[type="submit"],button:not([type])');
    if (button && !button.dataset.noDisable) {
      button.disabled = true;
      button.dataset.originalText = button.textContent;
      button.textContent = "Please wait...";
    }
  });
});
