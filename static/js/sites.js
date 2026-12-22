document.addEventListener('click', (event) => {
  const opener = event.target.closest('[data-open]');
  if (opener) document.getElementById(opener.dataset.open).showModal();
  if (event.target.closest('[data-close]')) event.target.closest('dialog').close();
});

// ダイアログの外側（背景）を押したら閉じる。入力中の追加フォームは閉じない
for (const dialog of document.querySelectorAll('dialog.detail')) {
  dialog.addEventListener('mousedown', (event) => {
    const box = dialog.getBoundingClientRect();
    const inside = event.clientX >= box.left && event.clientX <= box.right
      && event.clientY >= box.top && event.clientY <= box.bottom;
    if (event.target === dialog && !inside) dialog.close();
  });
}

for (const form of document.querySelectorAll('[data-confirm]')) {
  form.addEventListener('submit', (event) => {
    if (!confirm(form.dataset.confirm)) event.preventDefault();
  });
}

const progress = document.querySelector('.progress');
if (progress) {
  const text = progress.querySelector('p');
  const bar = progress.querySelector('progress');
  const poll = async () => {
    try {
      const status = await (await fetch(progress.dataset.statusUrl)).json();
      if (!status.running) {
        location.reload();
        return;
      }
      bar.max = status.total;
      bar.value = status.done;
      text.textContent = `巡回中です… ${Math.min(status.done + 1, status.total)} / ${status.total}件目　${status.current}`;
    } catch {
      text.textContent = '進み具合を確認できません。再接続しています…';
    }
    setTimeout(poll, 1000);
  };
  poll();
}
