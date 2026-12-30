const productGrid = document.getElementById("productGrid");
const productForm = document.getElementById("productForm");
const message = document.getElementById("message");
let products = [];

async function loadProducts() {
  const response = await fetch("/api/products");
  const result = await response.json();
  products = result.products || [];
  renderProducts();
}

function renderProducts() {
  const term = document.getElementById("searchInput").value.toLowerCase();
  const filtered = products.filter(p =>
    p.name.toLowerCase().includes(term) || p.category.toLowerCase().includes(term));
  document.getElementById("productCount").textContent = `${products.length} products`;
  document.getElementById("emptyState").hidden = filtered.length !== 0;
  productGrid.innerHTML = filtered.map(p => `
    <article class="product-card">
      <div class="product-top"><div class="product-emoji">🛒</div><span class="category">${escapeHtml(p.category)}</span></div>
      <h3>${escapeHtml(p.name)}</h3><div class="price">৳${Number(p.price).toFixed(2)}</div>
      <p class="stock">Available stock: ${p.stock}</p>
      <div class="card-actions">
        <button class="edit-btn" onclick="editProduct(${p.id})">Edit</button>
        <button class="delete-btn" onclick="deleteProduct(${p.id})">Delete</button>
      </div>
    </article>`).join("");
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch =>
    ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#039;" })[ch]);
}

productForm.addEventListener("submit", async event => {
  event.preventDefault();
  const id = document.getElementById("productId").value;
  const payload = {
    name: document.getElementById("productName").value.trim(),
    category: document.getElementById("productCategory").value,
    price: Number(document.getElementById("productPrice").value),
    stock: Number(document.getElementById("productStock").value)
  };
  if (!payload.name || !payload.category || payload.price < 0 || payload.stock < 0) {
    showMessage("Please enter valid product details.", true); return;
  }
  const response = await fetch(id ? `/api/products/${id}` : "/api/products", {
    method: id ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  const result = await response.json();
  if (!response.ok) { showMessage(result.error || "Request failed.", true); return; }
  resetForm();
  showMessage(id ? "Product updated successfully." : "Product added successfully.");
  await loadProducts();
});

function editProduct(id) {
  const p = products.find(item => item.id === id);
  if (!p) return;
  document.getElementById("productId").value = p.id;
  document.getElementById("productName").value = p.name;
  document.getElementById("productCategory").value = p.category;
  document.getElementById("productPrice").value = p.price;
  document.getElementById("productStock").value = p.stock;
  document.getElementById("formHeading").textContent = "Edit product";
  document.getElementById("saveButton").textContent = "Save Changes";
  document.getElementById("cancelButton").hidden = false;
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function deleteProduct(id) {
  if (!confirm("Are you sure you want to delete this product?")) return;
  const response = await fetch(`/api/products/${id}`, { method: "DELETE" });
  const result = await response.json();
  if (!response.ok) { showMessage(result.error || "Could not delete product.", true); return; }
  showMessage("Product deleted.");
  await loadProducts();
}

function resetForm() {
  productForm.reset();
  document.getElementById("productId").value = "";
  document.getElementById("formHeading").textContent = "Add a product";
  document.getElementById("saveButton").textContent = "Add Product";
  document.getElementById("cancelButton").hidden = true;
}

function showMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
}

document.getElementById("cancelButton").addEventListener("click", resetForm);
document.getElementById("searchInput").addEventListener("input", renderProducts);
loadProducts().catch(() => showMessage("Could not load products. Start the Flask server and refresh.", true));
