(() => {
  const toggle = document.querySelector('.menu-toggle');
  const links = document.getElementById(toggle.getAttribute('aria-controls'));
  const expanded = () => toggle.getAttribute('aria-expanded') === 'true';
  toggle.addEventListener('click', () => {
    toggle.setAttribute('aria-expanded', String(!expanded()));
  });
  links.parentElement.addEventListener('keydown', event => {
    if (event.key === 'Escape' && expanded()) {
      toggle.setAttribute('aria-expanded', 'false');
      toggle.focus();
    }
  });
  toggle.hidden = false;
})();

document.addEventListener('DOMContentLoaded', () => {
  const link = document.querySelector('.scroll-top');
  if (!link) return;
  const update = () => { link.hidden = window.scrollY < 400; };
  window.addEventListener('scroll', update, { passive: true });
  update();
});
