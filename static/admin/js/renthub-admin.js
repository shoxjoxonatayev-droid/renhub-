(function () {
  function initAmenityChips() {
    document.querySelectorAll("select[multiple]").forEach(function (select) {
      if (select.dataset.renthubChips === "true") return;
      var wrapper = select.closest(".fieldBox, .form-row");
      if (!wrapper) return;

      var label = wrapper.querySelector("label");
      var name = (label && label.textContent ? label.textContent : select.name).toLowerCase();
      if (!name.includes("qulaylik")) return;

      select.dataset.renthubChips = "true";
      select.style.display = "none";
      var chipBox = document.createElement("div");
      chipBox.className = "renthub-amenities";
      var count = document.createElement("span");
      count.className = "renthub-amenity-count";

      Array.from(select.options).forEach(function (option) {
        var chip = document.createElement("button");
        chip.type = "button";
        chip.className = "renthub-amenity-chip";
        chip.textContent = option.text;
        chip.classList.toggle("is-selected", option.selected);
        chip.addEventListener("click", function () {
          option.selected = !option.selected;
          chip.classList.toggle("is-selected", option.selected);
          updateCount();
        });
        chipBox.appendChild(chip);
      });
      chipBox.appendChild(count);
      select.insertAdjacentElement("afterend", chipBox);

      function updateCount() {
        var selected = Array.from(select.options).filter(function (option) {
          return option.selected;
        }).length;
        count.textContent = selected + " ta tanlandi";
      }
      updateCount();
    });
  }

  function initAddModal() {
    document.querySelectorAll('a[href]').forEach(function (link) {
      if (link.dataset.renthubModal === "true") return;
      var href = link.getAttribute("href");
      if (!href || !/\/add\/(?:[?].*)?$/.test(href)) return;
      link.dataset.renthubModal = "true";
      link.addEventListener("click", function (event) {
        if (event.ctrlKey || event.metaKey || event.shiftKey) return;
        event.preventDefault();
        var dialog = document.getElementById("renthub-add-dialog");
        if (!dialog) {
          dialog = document.createElement("dialog");
          dialog.id = "renthub-add-dialog";
          dialog.innerHTML = '<button type="button" id="renthub-add-close" aria-label="Yopish">×</button><iframe title="Yangi yozuv"></iframe>';
          document.body.appendChild(dialog);
          dialog.querySelector("#renthub-add-close").addEventListener("click", function () {
            dialog.close();
          });
          dialog.addEventListener("close", function () {
            window.location.reload();
          });
        }
        var url = new URL(href, window.location.origin);
        url.searchParams.set("_popup", "1");
        dialog.querySelector("iframe").src = url.toString();
        dialog.showModal();
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initAmenityChips();
    initAddModal();
  });
})();
