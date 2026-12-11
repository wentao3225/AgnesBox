// 下载图片/视频。
// - data URI / 同源路径：浏览器可直接保存
// - 跨域云端资源（Agnes 图床等）：交给后端代理，前端从同源下载，download 属性才生效
export function downloadFile(url, filename) {
  if (!url) return;

  const isLocal = url.startsWith('data:') || url.startsWith('/');
  const href = isLocal
    ? url
    : `/api/download?url=${encodeURIComponent(url)}&filename=${encodeURIComponent(filename)}`;

  const a = document.createElement('a');
  a.href = href;
  a.download = filename || 'download';
  document.body.appendChild(a);
  a.click();
  a.remove();
}
