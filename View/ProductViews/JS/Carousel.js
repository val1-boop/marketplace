// Carrusel de fotos de la ficha del producto (CSP script-src 'self': sin JavaScript en línea).
// Sin JavaScript se ve la primera foto; con JavaScript hay flechas, puntos y teclado.
(function () {
  var root = document.getElementById("carousel");
  if (!root) {
    return;
  }
  var slides = root.querySelectorAll(".carousel-slide");
  var dots = root.querySelectorAll(".carousel-dot");
  var current = 0;

  function show(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach(function (slide, i) {
      slide.classList.toggle("is-active", i === current);
    });
    dots.forEach(function (dot, i) {
      dot.classList.toggle("is-active", i === current);
    });
  }

  root.addEventListener("click", function (event) {
    var target = event.target instanceof Element ? event.target.closest("[data-carousel], [data-slide]") : null;
    if (!target) {
      return;
    }
    if (target.dataset.carousel) {
      show(current + Number(target.dataset.carousel));
    } else if (target.dataset.slide) {
      show(Number(target.dataset.slide));
    }
  });

  root.addEventListener("keydown", function (event) {
    if (event.key === "ArrowLeft") {
      show(current - 1);
    } else if (event.key === "ArrowRight") {
      show(current + 1);
    }
  });
})();