const contact = document.querySelector('#contact');
const link = document.querySelector('#contact-link');
const form = contact.querySelector('form');

if (typeof contact.showModal === 'function') {
  link.setAttribute('aria-haspopup', 'dialog');
  link.addEventListener('click', event => {
    event.preventDefault();
    contact.showModal();
  });
  form.querySelector('button[type="button"]').addEventListener('click', () => contact.close());
  contact.addEventListener('click', event => {
    if (event.target === contact) contact.close();
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    const fields = new FormData(form);
    const body = fields.get('message') + '\r\n\r\nReply to: ' + fields.get('email');
    const subject = encodeURIComponent(fields.get('subject'));
    window.location.href = link.href + '?subject=' + subject + '&body=' + encodeURIComponent(body);
    form.querySelector('[role="status"]').textContent =
      'Send the draft in your email app. If it didn’t open, copy your message and email tom@tommuellerphoto.com.';
  });
}
