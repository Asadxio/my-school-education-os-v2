// Handle sidebar tab switching & interactive copy buttons
document.addEventListener('DOMContentLoaded', () => {
  const sidebarLinks = document.querySelectorAll('.sidebar .nav-link');
  const sections = document.querySelectorAll('.content .doc-section');

  function showSection(hash) {
    if (!hash || hash === '#') hash = '#intro';
    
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
      const hash = link.getAttribute('href');
      showSection(hash);
    });
  });

  // Handle direct url load with hash
  if (window.location.hash) {
    showSection(window.location.hash);
  }

  // Add Copy buttons to pre code blocks
  document.querySelectorAll('pre code').forEach((codeBlock) => {
    const pre = codeBlock.parentNode;
    if (pre.querySelector('.copy-btn')) return;
    
    const copyBtn = document.createElement('button');
    copyBtn.className = 'copy-btn';
    copyBtn.innerText = 'Copy';
    copyBtn.addEventListener('click', () => {
      navigator.clipboard.writeText(codeBlock.innerText).then(() => {
        copyBtn.innerText = 'Copied!';
        copyBtn.style.background = '#10b981';
        setTimeout(() => {
          copyBtn.innerText = 'Copy';
          copyBtn.style.background = '';
        }, 2000);
      });
    });
    pre.style.position = 'relative';
    pre.appendChild(copyBtn);
  });
});

// Search filter implementation
function searchDocs() {
  const query = document.getElementById('search-input').value.toLowerCase();
  const sections = document.querySelectorAll('.content .doc-section');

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
