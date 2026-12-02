/* Reels en bucle (1 dic 2026): se reproducen sin sonido solo mientras están en pantalla.
   Si la persona pidió reducir el movimiento, no se reproducen solos: se muestran con controles. */
(function () {
  var reels = document.querySelectorAll("video[data-reel]");
  if (!reels.length) return;
  var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (quieto || !("IntersectionObserver" in window)) {
    reels.forEach(function (v) { v.controls = true; v.preload = "metadata"; });
    return;
  }
  var obs = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      var v = e.target;
      if (e.isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () { v.controls = true; }); }
      else { v.pause(); }
    });
  }, { threshold: 0.35 });
  reels.forEach(function (v) { obs.observe(v); });
})();
