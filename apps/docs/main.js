// Handle sidebar tab switching
document.addEventListener('DOMContentLoaded', () => {
  const sidebarLinks = document.querySelectorAll('.sidebar .nav-link');
  const sections = document.querySelectorAll('.content .doc-section');

  function showSection(hash) {
    if (!hash) hash = '#intro';
    
    // Deactivate all links & sections
    sidebarLinks.forEach(link => link.classList.remove('active'));
    sections.forEach(sec => sec.classList.remove('active'));

    // Activate selected link & section
    const targetLink = document.querySelector(`.sidebar a[href="${hash}"]`);
    const targetSection = document.querySelector(`.content ${hash}`);
    
    if (targetSection) {
      targetSection.classList.add('active');
      if (targetLink) targetLink.classList.add('active');
    }
  }

  // Monitor link clicks
  sidebarLinks.forEach(link => {
    link.addEventListener('click', (e) => {
      // Allow default hash navigation behavior
      const hash = link.getAttribute('href');
      showSection(hash);
    });
  });

  // Handle direct url load with hash
  if (window.location.hash) {
    showSection(window.location.hash);
  }
});

// Search filter implementation
function searchDocs() {
  const query = document.getElementById('search-input').value.toLowerCase();
  const sections = document.querySelectorAll('.content .doc-section');
  const links = document.querySelectorAll('.sidebar .nav-link');

  sections.forEach(section => {
    const text = section.innerText.toLowerCase();
    const hash = '#' + section.id;
    const correspondingLink = document.querySelector(`.sidebar a[href="${hash}"]`);

    if (text.includes(query)) {
      if (correspondingLink) correspondingLink.style.display = 'block';
    } else {
      if (correspondingLink) correspondingLink.style.display = 'none';
    }
  });
}
