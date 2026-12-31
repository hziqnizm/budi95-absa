// Officer management: activate, deactivate and delete accounts.

const deleteModal = document.getElementById('deleteModal');
let deleteId = null;

async function postAndReload(url) {
  const res = await send(url);
  if (res.ok) window.location.reload();
  else showToast((await res.json()).error, 'error');
}

function toggleOfficer(id) {
  postAndReload('/admin/officers/toggle/' + id);
}

function openDeleteModal(button) {
  deleteId = button.dataset.id;
  document.getElementById('deleteOfficerName').textContent = `"${button.dataset.name}"`;
  deleteModal.style.display = 'flex';
}

function closeDeleteModal() {
  deleteModal.style.display = 'none';
}

function confirmDelete() {
  closeDeleteModal();
  postAndReload('/admin/officers/delete/' + deleteId);
}

deleteModal.addEventListener('click', e => {
  if (e.target === deleteModal) closeDeleteModal();
});
