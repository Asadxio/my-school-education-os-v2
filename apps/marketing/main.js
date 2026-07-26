// Simple interactive features for Marketing Website
document.addEventListener('DOMContentLoaded', () => {
  // Animate mockup chart bars on load
  const bars = document.querySelectorAll('.mockup-chart-bars .bar');
  setTimeout(() => {
    bars.forEach(bar => {
      const height = bar.style.height || '10px';
      bar.style.height = '0px';
      setTimeout(() => {
        bar.style.transition = 'height 1.5s cubic-bezier(0.16, 1, 0.3, 1)';
        bar.style.height = height;
      }, 100);
    });
  }, 500);

  // Lazy reveal sections on scroll
  const sections = document.querySelectorAll('section');
  const observerOptions = {
    root: null,
    threshold: 0.1,
    rootMargin: '0px'
  };

  const observer = new IntersectionObserver((entries, observer) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
        observer.unobserve(entry.target);
      }
    });
  }, observerOptions);

  sections.forEach(section => {
    section.style.opacity = '0.9';
    section.style.transform = 'translateY(10px)';
    section.style.transition = 'opacity 0.8s ease-out, transform 0.8s ease-out';
    observer.observe(section);
  });
});
