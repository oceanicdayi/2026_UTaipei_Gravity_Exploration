/* 頁面載入後：排數學式（KaTeX）、掛上互動元件。 */
(function () {
  "use strict";

  function renderMath() {
    if (typeof window.renderMathInElement !== "function") return;
    Array.prototype.forEach.call(document.querySelectorAll(".arithmatex"), function (node) {
      window.renderMathInElement(node, {
        delimiters: [
          { left: "\\(", right: "\\)", display: false },
          { left: "\\[", right: "\\]", display: true },
        ],
        throwOnError: false,
      });
    });
  }

  function start() {
    renderMath();
    window.GravUI.mountAll();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
