const originSelect = document.querySelector("#origin");
const destinationSelect = document.querySelector("#destination");
const preferenceSelect = document.querySelector("#preference");
const routeForm = document.querySelector("#route-form");
const findRouteButton = document.querySelector("#find-route");
const swapButton = document.querySelector("#swap-cities");
const emptyState = document.querySelector("#empty-state");
const loadingState = document.querySelector("#loading-state");
const routeResult = document.querySelector("#route-result");
const noRoute = document.querySelector("#no-route");
const pageError = document.querySelector("#page-error");
const manageMessage = document.querySelector("#manage-message");
const adminAuthPanel = document.querySelector("#admin-auth-panel");
const adminAuthForm = document.querySelector("#admin-auth-form");
const adminTokenInput = document.querySelector("#admin-token");
const adminAuthSubmit = document.querySelector("#admin-auth-submit");
const adminAuthClear = document.querySelector("#admin-auth-clear");
const adminAuthStatus = document.querySelector("#admin-auth-status");
const cityAdminList = document.querySelector("#city-admin-list");
const routeAdminList = document.querySelector("#route-admin-list");
const routeFromSelect = document.querySelector("#route-from");
const routeToSelect = document.querySelector("#route-to");
const addRouteButton = document.querySelector("#route-admin-form button[type='submit']");

let network = {
  cities: [],
  routes: [],
  distance_unit: "project units",
  admin_auth_required: false,
};

function showPanel(panel) {
  emptyState.hidden = panel !== emptyState;
  loadingState.hidden = panel !== loadingState;
  routeResult.hidden = panel !== routeResult;
  noRoute.hidden = panel !== noRoute;
}

function setPageError(message) {
  pageError.textContent = message;
  pageError.hidden = !message;
}

function setManageMessage(message, isError = false) {
  manageMessage.textContent = message;
  manageMessage.classList.toggle("error", isError);
  manageMessage.hidden = !message;
}

function updateAdminAuthPanel(message = "", isError = false) {
  adminAuthPanel.hidden = !network.admin_auth_required;
  document.querySelector("#service-status").textContent =
    network.admin_auth_required ? "PUBLIC ROUTE PLANNER" : "LOCAL ROUTE PLANNER";
  if (!network.admin_auth_required) {
    return;
  }
  const hasToken = Boolean(sessionStorage.getItem("busroute-admin-token"));
  adminAuthSubmit.hidden = hasToken;
  adminAuthClear.hidden = !hasToken;
  adminAuthStatus.textContent = message || (hasToken
    ? "Editing is unlocked for this browser tab."
    : "Enter the server-provided token to manage cities and routes.");
  adminAuthStatus.classList.toggle("error", isError);
}

async function apiRequest(path, options = {}) {
  const requestOptions = { ...options };
  const headers = new Headers(options.headers || {});
  const method = (options.method || "GET").toUpperCase();
  if (network.admin_auth_required && method !== "GET" && method !== "HEAD") {
    const token = sessionStorage.getItem("busroute-admin-token");
    if (!token) {
      throw new Error("Enter the admin token above to make network changes.");
    }
    headers.set("Authorization", `Bearer ${token}`);
  }
  requestOptions.headers = headers;
  const response = await fetch(path, requestOptions);
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("The server returned an invalid response.");
  }
  if (!response.ok) {
    if (response.status === 401 && network.admin_auth_required) {
      sessionStorage.removeItem("busroute-admin-token");
      updateAdminAuthPanel("Admin token rejected. Enter it again.", true);
    }
    throw new Error(data.error?.message || "The request could not be completed.");
  }
  return data;
}

function appendOptions(select, cities, placeholder) {
  const previous = select.value;
  select.replaceChildren(new Option(placeholder, ""));
  for (const city of cities) {
    select.add(new Option(city.name, city.name));
  }
  select.disabled = cities.length === 0;
  if (cities.some((city) => city.name === previous)) {
    select.value = previous;
  } else if (cities.length > 0) {
    select.value = cities[0].name;
  }
}

function cityIndex(name) {
  return network.cities.findIndex((city) => city.name === name);
}

function renderCityAdmin() {
  cityAdminList.replaceChildren();
  for (const city of network.cities) {
    const row = document.createElement("li");
    row.className = "admin-row";

    const input = document.createElement("input");
    input.className = "city-edit-input";
    input.value = city.name;
    input.maxLength = 80;
    input.setAttribute("aria-label", `Edit ${city.name}`);
    input.dataset.cityName = "";

    const save = document.createElement("button");
    save.type = "button";
    save.className = "admin-action";
    save.textContent = "Save";
    save.dataset.action = "save-city";
    save.dataset.id = city.id;

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "admin-action danger";
    remove.textContent = "Remove";
    remove.dataset.action = "delete-city";
    remove.dataset.id = city.id;
    remove.setAttribute("aria-label", `Remove ${city.name}`);

    row.append(input, save, remove);
    cityAdminList.append(row);
  }
}

function renderRouteAdmin() {
  routeAdminList.replaceChildren();
  for (const route of network.routes) {
    const row = document.createElement("li");
    row.className = "admin-row";

    const label = document.createElement("span");
    label.className = "admin-row-label";
    label.textContent = `${route.from_city} ↔ ${route.to_city}`;

    const distance = document.createElement("input");
    distance.className = "route-edit-distance";
    distance.type = "number";
    distance.min = "0";
    distance.step = "1";
    distance.value = route.distance;
    distance.setAttribute("aria-label", `Distance for ${route.from_city} to ${route.to_city}`);

    const save = document.createElement("button");
    save.type = "button";
    save.className = "admin-action";
    save.textContent = "Save";
    save.dataset.action = "save-route";
    save.dataset.id = route.id;

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "admin-action danger";
    remove.textContent = "Remove";
    remove.dataset.action = "delete-route";
    remove.dataset.id = route.id;
    remove.setAttribute("aria-label", `Remove route ${route.from_city} to ${route.to_city}`);

    row.append(label, distance, save, remove);
    routeAdminList.append(row);
  }
}

function renderNetwork(data) {
  network = data;
  updateAdminAuthPanel();
  const firstDestination = destinationSelect.value;
  const firstRouteDestination = routeToSelect.value;
  appendOptions(originSelect, network.cities, "Choose a starting city");
  appendOptions(destinationSelect, network.cities, "Choose a destination");
  appendOptions(routeFromSelect, network.cities, "Choose a city");
  appendOptions(routeToSelect, network.cities, "Choose a city");
  if (!firstDestination && network.cities.length > 1) {
    destinationSelect.value = network.cities[network.cities.length - 1].name;
  }
  if (!firstRouteDestination && network.cities.length > 1) {
    routeToSelect.value = network.cities[1].name;
  }

  const canPlan = network.cities.length > 0;
  findRouteButton.disabled = !canPlan;
  swapButton.disabled = network.cities.length < 2;
  addRouteButton.disabled = network.cities.length < 2;
  renderCityAdmin();
  renderRouteAdmin();
}

adminAuthForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const token = adminTokenInput.value;
  try {
    await apiRequest("/api/admin/status", {
      headers: { Authorization: `Bearer ${token}` },
    });
    sessionStorage.setItem("busroute-admin-token", token);
    adminTokenInput.value = "";
    updateAdminAuthPanel("Editing is unlocked for this browser tab.");
  } catch (error) {
    updateAdminAuthPanel(error.message, true);
  }
});

adminAuthClear.addEventListener("click", () => {
  sessionStorage.removeItem("busroute-admin-token");
  updateAdminAuthPanel("Editing is locked.");
});

async function loadNetwork() {
  try {
    renderNetwork(await apiRequest("/api/network"));
    setPageError("");
  } catch (error) {
    setPageError(error.message);
    findRouteButton.disabled = true;
    swapButton.disabled = true;
  }
}

function renderRoute(data) {
  const path = document.querySelector("#route-path");
  path.replaceChildren();

  for (let index = 0; index < data.path.length; index += 1) {
    const stop = document.createElement("li");
    stop.className = "route-stop";

    const marker = document.createElement("span");
    marker.className = "stop-marker";
    marker.setAttribute("aria-hidden", "true");

    const name = document.createElement("span");
    name.className = "stop-name";
    name.textContent = data.path[index];

    const kind = document.createElement("span");
    kind.className = "stop-kind";
    kind.textContent = index === 0
      ? "START"
      : index === data.path.length - 1 ? "DESTINATION" : "STOP";

    stop.append(marker, name, kind);
    if (index < data.legs.length) {
      const leg = document.createElement("span");
      leg.className = "leg-distance";
      leg.textContent = `${new Intl.NumberFormat().format(data.legs[index].distance)} ${data.distance_unit}`;
      leg.setAttribute(
        "aria-label",
        `Distance to ${data.path[index + 1]}: ${data.legs[index].distance} ${data.distance_unit}`,
      );
      stop.append(leg);
    }
    path.append(stop);
  }

  const stopCount = data.path.length;
  const preferenceLabel = data.preference === "stops" ? "FEWEST STOPS" : "SHORTEST DISTANCE";
  document.querySelector("#route-heading").textContent = preferenceLabel;
  document.querySelector("#route-stop-count").textContent =
    `${stopCount} ${stopCount === 1 ? "CITY" : "CITIES"}`;
  document.querySelector("#route-summary").textContent =
    `${data.source} to ${data.destination}`;
  document.querySelector("#route-title").textContent =
    stopCount === 1 ? data.path[0] : `${data.path[0]} to ${data.path[stopCount - 1]}`;
  document.querySelector("#route-distance").textContent =
    new Intl.NumberFormat().format(data.distance);
  document.querySelector("#distance-unit").textContent = data.distance_unit;
  document.querySelector("#route-leg-count").textContent =
    `${Math.max(0, stopCount - 1)} ${stopCount - 1 === 1 ? "LEG" : "LEGS"}`;
  showPanel(routeResult);
}

routeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setPageError("");
  showPanel(loadingState);
  findRouteButton.disabled = true;

  const query = new URLSearchParams({
    source: String(cityIndex(originSelect.value)),
    destination: String(cityIndex(destinationSelect.value)),
    preference: preferenceSelect.value,
  });

  try {
    const data = await apiRequest(`/api/route?${query.toString()}`);
    if (!data.reachable) {
      document.querySelector("#no-route-message").textContent =
        `There is no available route from ${data.source} to ${data.destination}.`;
      showPanel(noRoute);
      return;
    }
    renderRoute(data);
  } catch (error) {
    setPageError(error.message);
    showPanel(emptyState);
  } finally {
    findRouteButton.disabled = network.cities.length === 0;
  }
});

swapButton.addEventListener("click", () => {
  const origin = originSelect.value;
  originSelect.value = destinationSelect.value;
  destinationSelect.value = origin;
});

document.querySelector("#city-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const name = new FormData(form).get("name");
  try {
    renderNetwork(await apiRequest("/api/cities", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    }));
    form.reset();
    setManageMessage("City added.");
  } catch (error) {
    setManageMessage(error.message, true);
  }
});

document.querySelector("#route-admin-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    from_city_id: cityIndex(routeFromSelect.value),
    to_city_id: cityIndex(routeToSelect.value),
    distance: Number(document.querySelector("#route-distance-input").value),
  };
  try {
    renderNetwork(await apiRequest("/api/routes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }));
    document.querySelector("#route-distance-input").value = "";
    setManageMessage("Route added.");
  } catch (error) {
    setManageMessage(error.message, true);
  }
});

document.querySelector(".management-panel").addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) {
    return;
  }
  const id = button.dataset.id;
  const city = button.closest(".admin-row").querySelector(".city-edit-input");
  const distance = button.closest(".admin-row").querySelector(".route-edit-distance");
  const isCity = button.dataset.action.endsWith("city");
  let path;
  let method;
  let body;

  if (button.dataset.action === "save-city") {
    path = `/api/cities/${id}`;
    method = "PUT";
    body = { name: city.value };
  } else if (button.dataset.action === "delete-city") {
    path = `/api/cities/${id}`;
    method = "DELETE";
  } else if (button.dataset.action === "save-route") {
    const current = network.routes[Number(id)];
    path = `/api/routes/${id}`;
    method = "PUT";
    body = {
      from_city_id: current.from_city_id,
      to_city_id: current.to_city_id,
      distance: Number(distance.value),
    };
  } else if (button.dataset.action === "delete-route") {
    path = `/api/routes/${id}`;
    method = "DELETE";
  } else {
    return;
  }

  const options = { method };
  if (body) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }
  try {
    renderNetwork(await apiRequest(path, options));
    setManageMessage(isCity ? "City changes saved." : "Route changes saved.");
  } catch (error) {
    setManageMessage(error.message, true);
  }
});

loadNetwork();
