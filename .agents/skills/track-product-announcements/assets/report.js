(() => {
  const searchInput = document.querySelector("#search-input");
  const companyFilter = document.querySelector("#company-filter");
  const categoryFilter = document.querySelector("#category-filter");
  const resetButton = document.querySelector("#reset-filters");
  const resultCount = document.querySelector("#result-count");
  const emptyState = document.querySelector("#empty-state");
  const cards = [...document.querySelectorAll(".announcement-card")];

  const applyFilters = () => {
    const query = searchInput.value.trim().toLowerCase();
    const company = companyFilter.value;
    const category = categoryFilter.value;
    let visible = 0;

    cards.forEach((card) => {
      const matches =
        (!query || card.dataset.search.includes(query)) &&
        (!company || card.dataset.company === company) &&
        (!category || card.dataset.category === category);
      card.hidden = !matches;
      if (matches) visible += 1;
    });

    resultCount.textContent = `${visible} of ${cards.length} announcements shown`;
    emptyState.hidden = visible !== 0;
  };

  [searchInput, companyFilter, categoryFilter].forEach((control) => {
    control.addEventListener("input", applyFilters);
    control.addEventListener("change", applyFilters);
  });

  resetButton.addEventListener("click", () => {
    searchInput.value = "";
    companyFilter.value = "";
    categoryFilter.value = "";
    applyFilters();
    searchInput.focus();
  });

  applyFilters();
})();
