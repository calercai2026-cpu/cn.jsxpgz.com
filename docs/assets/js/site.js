'use strict';
/**
 * 鑫普干燥中文站 —— 前端交互。
 *
 * 纯静态站点，没有框架依赖。只做三件事：
 *   1. 移动端导航抽屉与二级菜单展开
 *   2. 工程案例图集灯箱
 *   3. 顶部导航在滚动后加投影
 */
(function () {
  var doc = document;

  /* ---------------------------------------------------------- 导航抽屉 */

  var navToggle = doc.querySelector('.nav-toggle');
  var nav = doc.getElementById('site-nav');

  if (navToggle && nav) {
    navToggle.addEventListener('click', function () {
      var opened = nav.classList.toggle('is-open');
      navToggle.setAttribute('aria-expanded', opened ? 'true' : 'false');
    });

    // 点击导航中的链接后收起抽屉
    nav.addEventListener('click', function (event) {
      if (event.target.closest('a')) {
        nav.classList.remove('is-open');
        navToggle.setAttribute('aria-expanded', 'false');
      }
    });

    doc.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && nav.classList.contains('is-open')) {
        nav.classList.remove('is-open');
        navToggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  /* -------------------------------------------------- 二级菜单（移动端） */

  Array.prototype.forEach.call(
    doc.querySelectorAll('.nav-item.has-children'),
    function (item) {
      var button = item.querySelector('.sub-toggle');
      if (!button) return;
      button.addEventListener('click', function (event) {
        event.preventDefault();
        var opened = item.classList.toggle('is-open');
        button.setAttribute('aria-expanded', opened ? 'true' : 'false');
      });
    }
  );

  /* ------------------------------------------------------------- 灯箱 */

  var lightbox = doc.createElement('div');
  lightbox.className = 'lightbox';
  lightbox.setAttribute('role', 'dialog');
  lightbox.setAttribute('aria-modal', 'true');
  lightbox.setAttribute('aria-hidden', 'true');
  lightbox.innerHTML =
    '<button type="button" class="lightbox-close" aria-label="关闭大图">&times;</button>'
    + '<div class="lightbox-figure"></div>';
  doc.body.appendChild(lightbox);

  var lightboxFigure = lightbox.querySelector('.lightbox-figure');
  var lightboxClose = lightbox.querySelector('.lightbox-close');

  function showImage(source, description) {
    // 大图在打开时才插进 DOM，避免页面里留一个没有 src 的 img
    lightboxFigure.innerHTML = '';
    var image = doc.createElement('img');
    image.src = source;
    image.alt = description || '';
    lightboxFigure.appendChild(image);
    lightbox.classList.add('is-open');
    lightbox.setAttribute('aria-hidden', 'false');
    doc.body.style.overflow = 'hidden';
    lightboxClose.focus();
  }

  function hideImage() {
    lightbox.classList.remove('is-open');
    lightbox.setAttribute('aria-hidden', 'true');
    lightboxFigure.innerHTML = '';
    doc.body.style.overflow = '';
  }

  Array.prototype.forEach.call(
    doc.querySelectorAll('.gallery-link'),
    function (link) {
      link.addEventListener('click', function (event) {
        event.preventDefault();
        var image = link.querySelector('img');
        // 用 img 的 src 打开大图。href 是线上绝对地址，本地预览时会跳到
        // 未上线的域名；src 始终是当前站点下的相对路径。
        var source = image ? image.getAttribute('src') : '';
        if (!source) return;
        showImage(source, image ? image.alt : '');
      });
    }
  );

  lightboxClose.addEventListener('click', hideImage);
  lightbox.addEventListener('click', function (event) {
    if (event.target === lightbox) hideImage();
  });
  doc.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && lightbox.classList.contains('is-open')) hideImage();
  });

  /* ------------------------------------------------- 滚动后的导航投影 */

  var header = doc.querySelector('.site-header');
  if (header) {
    var applyShadow = function () {
      header.style.boxShadow = window.scrollY > 8
        ? '0 8px 24px rgba(18, 44, 92, .10)'
        : '';
    };
    window.addEventListener('scroll', applyShadow, { passive: true });
    applyShadow();
  }
})();
