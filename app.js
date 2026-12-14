document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.flash-close').forEach(button => button.addEventListener('click', () => button.parentElement.remove()));
  const fileInput = document.getElementById('note-file');
  const fileLabel = document.getElementById('file-label');
  if (fileInput && fileLabel) fileInput.addEventListener('change', () => {
    fileLabel.textContent = fileInput.files.length ? fileInput.files[0].name : 'Choose a file to upload';
  });
});
