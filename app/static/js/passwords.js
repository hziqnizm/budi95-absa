// Show or hide the text of a password field. Used by the login page and the officer forms.
document.querySelectorAll('[data-shows]').forEach(button => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.shows);
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    const icon = button.querySelector('i') || button;
    icon.classList.toggle('bi-eye', !show);
    icon.classList.toggle('bi-eye-slash', show);
  });
});
