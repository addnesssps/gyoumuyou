// ハンバーガーメニューの開閉
document.addEventListener("DOMContentLoaded", function () {
  var toggle = document.querySelector(".menu-toggle");
  var nav = document.querySelector(".nav");

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      nav.classList.toggle("open");
    });
  }

  // ナビリンクをクリックしたらメニューを閉じる
  var navLinks = document.querySelectorAll(".nav-list a");
  navLinks.forEach(function (link) {
    link.addEventListener("click", function () {
      nav.classList.remove("open");
    });
  });

  // スクロール時のヘッダー影
  var header = document.querySelector(".header");
  window.addEventListener("scroll", function () {
    if (window.scrollY > 10) {
      header.style.boxShadow = "0 2px 8px rgba(0,0,0,0.08)";
    } else {
      header.style.boxShadow = "none";
    }
  });
});
