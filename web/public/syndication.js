const chinese = document.documentElement.lang.startsWith("zh");
for (const block of document.querySelectorAll("pre")) {
  if (!navigator.clipboard?.writeText) break;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "button";
  button.setAttribute("aria-live", "polite");
  const label = block.closest("#feed")
    ? (chinese ? "复制订阅地址" : "Copy RSS address")
    : (chinese ? "复制嵌入代码" : "Copy embed code");
  button.textContent = label;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(block.textContent);
      button.textContent = chinese ? "已复制" : "Copied";
    } catch {
      const selection = window.getSelection();
      selection?.selectAllChildren(block);
      button.textContent = chinese ? "请手动复制选中的内容" : "Copy the selected text manually";
    }
    setTimeout(() => { button.textContent = label; }, 3000);
  });
  block.before(button);
}
