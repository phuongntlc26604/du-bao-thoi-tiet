"""Đọc API thời tiết và hiển thị dự báo theo tỉnh thành, ngày tháng."""

from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from json import JSONDecodeError, dumps, loads
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


WEATHER_URL = "https://eth.cnnd.vn/api-weather.htm"
HOST = "127.0.0.1"
PORT = 8001


def read_weather():
    """Tải và kiểm tra dữ liệu dự báo từ API thời tiết."""
    request = Request(
        WEATHER_URL,
        headers={"Accept": "application/json", "User-Agent": "Weather dashboard"},
    )
    with urlopen(request, timeout=30) as response:
        payload = loads(response.read().decode("utf-8"))

    if (
        not isinstance(payload, dict)
        or payload.get("code") != 200
        or not isinstance(payload.get("data"), list)
    ):
        raise ValueError("API không trả về danh sách dự báo hợp lệ.")

    locations = []
    for row in payload["data"]:
        if not isinstance(row, dict):
            raise ValueError("API có địa điểm thời tiết không hợp lệ.")
        forecasts = row.get("forecast") or []
        if not isinstance(forecasts, list):
            raise ValueError("API có danh sách dự báo không hợp lệ.")
        current = row.get("current_weather") or {}
        if not isinstance(current, dict):
            raise ValueError("API có dữ liệu thời tiết hiện tại không hợp lệ.")
        locations.append({
            "location": row.get("location", ""),
            "address": row.get("address", ""),
            "province": row.get("province", ""),
            "current_weather": {
                key: current.get(key, "")
                for key in ("temperature", "status", "real_feel", "humidity",
                            "air_quality", "modified_date")
            },
            "forecast": [
                {
                    key: forecast.get(key, "")
                    for key in ("date", "high", "low", "status", "status_icon",
                                "predictability")
                }
                for forecast in forecasts
                if isinstance(forecast, dict)
            ],
        })
    return locations


def render_page(locations, error=""):
    """Tạo trang dashboard; dữ liệu JSON được nhúng an toàn cho JavaScript."""
    page_data = dumps(locations, ensure_ascii=False).replace("<", "\\u003c")
    output = [
        "<!doctype html>",
        '<html lang="vi"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="theme-color" content="#eff8f6">',
        "<title>Dự báo thời tiết Việt Nam</title>",
        """<style>
            :root {
                color-scheme: light;
                font-family: Inter, ui-sans-serif, system-ui, -apple-system,
                    BlinkMacSystemFont, "Segoe UI", sans-serif;
                color: #173a45;
                background: #eff8f6;
                font-synthesis: none;
                text-rendering: optimizeLegibility;
                --ink: #173a45;
                --muted: #71858b;
                --line: #e4efed;
                --teal: #148d83;
            }
            * { box-sizing: border-box; }
            body {
                margin: 0;
                min-width: 320px;
                background:
                    radial-gradient(ellipse at 86% 0%, #d7f0e9 0, transparent 34rem),
                    #eff8f6;
            }
            button, input { font: inherit; }
            button { color: inherit; }
            .topbar {
                max-width: 1240px;
                margin: 0 auto;
                padding: 22px 28px;
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 20px;
            }
            .brand { display: flex; align-items: center; gap: 11px; font-weight: 760; }
            .brand-mark {
                display: grid; place-items: center; width: 40px; height: 40px;
                border-radius: 14px; color: white; font-size: 21px;
                background: linear-gradient(145deg, #24b5a4, #137e83);
                box-shadow: 0 7px 16px #138b8333;
            }
            .brand-name { font-size: 16px; letter-spacing: -.3px; }
            .top-note { color: var(--muted); font-size: 13px; }
            main { max-width: 1240px; margin: 0 auto; padding: 6px 28px 60px; }
            .hero {
                position: relative; overflow: hidden; min-height: 238px;
                padding: 36px 42px; border-radius: 28px; color: white;
                background: linear-gradient(115deg, #123f50 0%, #176b70 58%, #2ba996 100%);
                box-shadow: 0 20px 50px #174c4820;
            }
            .hero:before, .hero:after {
                content: ""; position: absolute; border-radius: 50%; pointer-events: none;
                background: #ffffff0d;
            }
            .hero:before { width: 330px; height: 330px; right: 12%; top: -210px; }
            .hero:after { width: 270px; height: 270px; right: -52px; bottom: -180px; }
            .hero-content { position: relative; z-index: 1; max-width: 700px; }
            .eyebrow {
                display: inline-flex; align-items: center; gap: 8px; margin-bottom: 15px;
                color: #c4eeeb; font-size: 12px; font-weight: 700;
                letter-spacing: 1.4px; text-transform: uppercase;
            }
            .live-dot { width: 7px; height: 7px; border-radius: 50%; background: #82e3bf; }
            h1 { margin: 0; font-size: clamp(29px, 4vw, 43px); letter-spacing: -1.5px; }
            .hero p { max-width: 510px; margin: 12px 0 0; color: #d3e8e7; line-height: 1.7; }
            .hero-meta { display: flex; flex-wrap: wrap; gap: 10px 24px; margin-top: 23px; }
            .hero-meta span { color: #e1f3f0; font-size: 13px; }
            .hero-art {
                position: absolute; z-index: 1; right: 8%; top: 50%; transform: translateY(-50%);
                width: 128px; height: 128px; border: 1px solid #ffffff20;
                border-radius: 38px; display: grid; place-items: center;
                background: #ffffff0d; font-size: 66px; backdrop-filter: blur(7px);
            }
            .section-head {
                display: flex; align-items: end; justify-content: space-between; gap: 18px;
                margin: 36px 0 18px;
            }
            .section-head h2 { margin: 0; font-size: 22px; letter-spacing: -.6px; }
            .section-head p { margin: 6px 0 0; color: var(--muted); font-size: 13px; }
            .controls { display: flex; align-items: center; gap: 10px; }
            .search-wrap { position: relative; }
            .search-icon { position: absolute; left: 13px; top: 11px; color: #7d9698; }
            .search {
                width: 245px; height: 42px; padding: 0 13px 0 38px;
                border: 1px solid #dfeae8; border-radius: 13px; outline: none;
                color: var(--ink); background: #fff;
            }
            .search:focus { border-color: #69bdb1; box-shadow: 0 0 0 3px #52b7a51c; }
            .refresh, .back-button {
                height: 42px; padding: 0 15px; border: 1px solid #dfeae8;
                border-radius: 13px; background: #fff; cursor: pointer;
                transition: .18s ease;
            }
            .refresh:hover, .back-button:hover { border-color: #8bcac0; color: #087c72; }
            .date-strip {
                display: flex; gap: 9px; overflow-x: auto; padding: 3px 1px 14px;
                scrollbar-width: thin; scrollbar-color: #b7d8d2 transparent;
            }
            .date-button {
                flex: 0 0 auto; min-width: 92px; padding: 11px 14px;
                border: 1px solid #e0ece9; border-radius: 14px; color: #61777d;
                background: #fff; cursor: pointer; text-align: left; transition: .18s ease;
            }
            .date-button strong, .date-button span { display: block; }
            .date-button strong { font-size: 13px; color: #34545c; }
            .date-button span { margin-top: 4px; font-size: 11px; }
            .date-button:hover { border-color: #8bcac0; }
            .date-button.active {
                border-color: #168f83; color: white; background: #168f83;
                box-shadow: 0 7px 15px #168f832b;
            }
            .date-button.active strong { color: white; }
            .results-note { display: flex; justify-content: space-between; color: var(--muted);
                font-size: 12px; margin: 4px 2px 13px; }
            .weather-grid {
                display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px;
            }
            .province-section { margin-top: 21px; }
            .province-heading {
                display: flex; align-items: baseline; justify-content: space-between;
                gap: 12px; margin: 0 2px 10px;
            }
            .province-heading h3 { margin: 0; color: #355a60; font-size: 15px; }
            .province-heading span { color: var(--muted); font-size: 11px; }
            .weather-card {
                min-width: 0; padding: 18px; border: 1px solid #e5eeec;
                border-radius: 19px; background: #fff; cursor: pointer;
                box-shadow: 0 5px 15px #284d4b08; transition: transform .18s, box-shadow .18s;
            }
            .weather-card:hover { transform: translateY(-3px); box-shadow: 0 13px 25px #284d4b12; }
            .card-place { display: flex; justify-content: space-between; gap: 8px; }
            .place-name { overflow: hidden; color: #1d424b; font-size: 15px;
                font-weight: 740; text-overflow: ellipsis; white-space: nowrap; }
            .place-address { margin-top: 4px; overflow: hidden; color: #8b9b9e;
                font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
            .weather-main { display: flex; align-items: center; justify-content: space-between;
                min-height: 91px; gap: 8px; }
            .weather-icon { width: 57px; height: 57px; object-fit: contain; }
            .temp-range { display: flex; align-items: baseline; gap: 7px; }
            .temp-high { color: #244b53; font-size: 26px; font-weight: 740; letter-spacing: -1px; }
            .temp-low { color: #97a8aa; font-size: 15px; }
            .weather-status { min-height: 35px; margin: 0; color: #60777c;
                font-size: 12px; line-height: 1.45; }
            .card-foot {
                display: flex; justify-content: space-between; align-items: center;
                margin-top: 13px; padding-top: 12px; border-top: 1px solid #edf2f1;
                color: #71858b; font-size: 11px;
            }
            .rain-pill { padding: 5px 8px; border-radius: 9px; color: #25817f;
                background: #edf8f7; font-weight: 650; }
            .empty {
                grid-column: 1 / -1; padding: 38px 20px; border: 1px dashed #cbdedb;
                border-radius: 18px; color: var(--muted); text-align: center;
            }
            .detail-head {
                display: flex; justify-content: space-between; align-items: center;
                gap: 16px; margin: 30px 0 18px;
            }
            .detail-title { display: flex; align-items: center; gap: 14px; }
            .detail-icon {
                width: 58px; height: 58px; object-fit: contain; border-radius: 17px;
                background: #fff; padding: 7px;
            }
            .detail-title h2 { margin: 0; font-size: 25px; letter-spacing: -.7px; }
            .detail-title p { margin: 4px 0 0; color: var(--muted); font-size: 13px; }
            .detail-current {
                display: grid; grid-template-columns: 1.2fr repeat(3, 1fr); gap: 1px;
                overflow: hidden; margin-bottom: 20px; border: 1px solid #e2eeeb;
                border-radius: 18px; background: #e8f0ee;
            }
            .metric { padding: 17px 19px; background: white; }
            .metric-label { display: block; color: #829397; font-size: 11px; }
            .metric-value { display: block; margin-top: 7px; color: #224b53;
                font-size: 18px; font-weight: 720; }
            .detail-grid { grid-template-columns: repeat(5, minmax(0, 1fr)); }
            .detail-grid .weather-card { cursor: default; }
            .detail-grid .weather-card:hover { transform: none; }
            .loading, .error {
                max-width: 720px; margin: 45px auto; padding: 22px;
                border-radius: 16px; background: #fff; text-align: center;
            }
            .error { color: #9c3939; background: #fff0ef; }
            footer { padding-top: 32px; color: #91a1a2; font-size: 11px; text-align: center; }
            @media (max-width: 1000px) {
                .weather-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
                .detail-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
                .hero-art { right: 5%; }
            }
            @media (max-width: 720px) {
                .topbar { padding: 17px 18px; }
                main { padding: 4px 18px 42px; }
                .top-note { display: none; }
                .hero { min-height: 220px; padding: 28px 25px; border-radius: 23px; }
                .hero-art { width: 76px; height: 76px; right: 22px; top: 31px;
                    transform: none; border-radius: 25px; font-size: 40px; }
                .hero-content { max-width: 78%; }
                .hero p { font-size: 13px; }
                .section-head { align-items: start; flex-direction: column; margin-top: 29px; }
                .controls { width: 100%; }
                .search-wrap { flex: 1; }
                .search { width: 100%; }
                .weather-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
                .weather-card { padding: 14px; border-radius: 16px; }
                .detail-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
                .detail-current { grid-template-columns: repeat(2, 1fr); }
                .detail-head { align-items: flex-start; }
                .detail-title h2 { font-size: 20px; }
                .back-button { padding: 0 11px; white-space: nowrap; }
            }
            @media (max-width: 390px) {
                .weather-grid { grid-template-columns: 1fr; }
                .hero-content { max-width: 100%; }
                .hero-art { opacity: .35; }
                .refresh { padding: 0 11px; }
            }
            @media (prefers-reduced-motion: reduce) {
                *, *:before, *:after { scroll-behavior: auto !important; transition: none !important; }
            }
        </style></head><body>""",
        """<header class="topbar">
            <div class="brand"><div class="brand-mark" aria-hidden="true">☀</div>
                <span class="brand-name">Mây Trời <span style="color:#168f83">Việt Nam</span></span>
            </div>
            <div class="top-note">Dự báo thời tiết theo tỉnh thành</div>
        </header><main>""",
    ]

    if error:
        output.append(f'<p class="error">{escape(error)}</p>')
    else:
        output.extend([
            """<section class="hero">
                <div class="hero-content">
                    <div class="eyebrow"><span class="live-dot"></span> CẬP NHẬT THỜI TIẾT</div>
                    <h1>Chạm vào nhịp trời.</h1>
                    <p>Theo dõi dự báo từng ngày tại các tỉnh thành trên cả nước, để mỗi hành trình luôn vừa vặn với thời tiết.</p>
                    <div class="hero-meta" id="hero-meta"></div>
                </div>
                <div class="hero-art" aria-hidden="true">🌤️</div>
            </section>
            <section aria-labelledby="forecast-heading">
                <div class="section-head">
                    <div><h2 id="forecast-heading">Thời tiết theo tỉnh thành</h2>
                        <p id="results-subtitle">Chọn ngày để xem dự báo trên toàn quốc</p></div>
                    <div class="controls">
                        <label class="search-wrap">
                            <span class="search-icon" aria-hidden="true">⌕</span>
                            <input class="search" id="location-search" type="search"
                                placeholder="Tìm tỉnh, thành phố..." autocomplete="off"
                                aria-label="Tìm tỉnh thành">
                        </label>
                        <button class="refresh" type="button" onclick="window.location.reload()">↻ Làm mới</button>
                    </div>
                </div>
                <div class="date-strip" id="date-strip" aria-label="Chọn ngày dự báo"></div>
                <div id="forecast-view"></div>
            </section>
            <footer>Dữ liệu thời tiết được cung cấp bởi API thời tiết · Nhiệt độ tính bằng °C</footer>""",
            f'<script id="weather-data" type="application/json">{page_data}</script>',
            """<script>
                (() => {
                    const locations = JSON.parse(document.getElementById("weather-data").textContent);
                    const dateStrip = document.getElementById("date-strip");
                    const forecastView = document.getElementById("forecast-view");
                    const searchInput = document.getElementById("location-search");
                    const subtitle = document.getElementById("results-subtitle");
                    const heroMeta = document.getElementById("hero-meta");
                    const collator = new Intl.Collator("vi");
                    let activeDate = "";
                    let selectedLocation = null;

                    const dateKey = (value) => (value || "").slice(0, 10);
                    const dateLabel = (value, options) => {
                        const date = new Date(value + "T12:00:00");
                        return new Intl.DateTimeFormat("vi-VN", options).format(date);
                    };
                    const text = (element, value) => { element.textContent = value || ""; return element; };
                    const element = (tag, className, value) => {
                        const node = document.createElement(tag);
                        if (className) node.className = className;
                        if (value !== undefined) text(node, value);
                        return node;
                    };
                    const iconUrl = (forecast) => {
                        const url = forecast && forecast.status_icon;
                        return typeof url === "string" && url.startsWith("https://") ? url : "";
                    };
                    const currentForecast = (location, date) =>
                        (location.forecast || []).find((item) => dateKey(item.date) === date);
                    const provinceName = (location) => location.province ||
                        (location.address || "").split(",").pop().trim() ||
                        location.location || "Chưa rõ tỉnh thành";

                    const dates = [...new Set(locations.flatMap((location) =>
                        (location.forecast || []).map((item) => dateKey(item.date)).filter(Boolean)
                    ))].sort();
                    activeDate = dates[0] || "";
                    const sortedLocations = [...locations].sort((a, b) =>
                        collator.compare(provinceName(a), provinceName(b)) ||
                        collator.compare(a.location || a.address || "", b.location || b.address || "")
                    );
                    const provinceCount = new Set(sortedLocations.map(provinceName)).size;
                    const updated = locations[0] && locations[0].current_weather &&
                        locations[0].current_weather.modified_date;
                    const updateLabel = updated
                        ? "Cập nhật " + dateLabel(dateKey(updated), {day:"numeric", month:"long"})
                        : "Dự báo 10 ngày";
                    heroMeta.append(
                        text(element("span"), provinceCount + " tỉnh thành"),
                        text(element("span"), dates.length + " ngày dự báo"),
                        text(element("span"), updateLabel)
                    );

                    function renderDates() {
                        dateStrip.replaceChildren();
                        dates.forEach((date) => {
                            const button = element("button", "date-button" + (date === activeDate ? " active" : ""));
                            button.type = "button";
                            button.setAttribute("aria-pressed", String(date === activeDate));
                            button.append(
                                text(element("strong"), dateLabel(date, {weekday:"short"})),
                                text(element("span"), dateLabel(date, {day:"numeric", month:"short"}))
                            );
                            button.addEventListener("click", () => {
                                activeDate = date;
                                selectedLocation = null;
                                render();
                            });
                            dateStrip.append(button);
                        });
                    }

                    function makeWeatherCard(location, forecast, detailed) {
                        const card = element("article", "weather-card");
                        const place = element("div", "card-place");
                        const nameGroup = element("div");
                        const name = location.location || location.address || "Chưa rõ địa điểm";
                        const address = location.address || name;
                        nameGroup.append(
                            text(element("div", "place-name"), name),
                            text(element("div", "place-address"), address)
                        );
                        place.append(nameGroup);
                        const range = element("div", "temp-range");
                        range.append(
                            text(element("span", "temp-high"), (forecast.high || "—") + "°"),
                            text(element("span", "temp-low"), (forecast.low || "—") + "°")
                        );
                        const weather = element("div", "weather-main");
                        const icon = document.createElement("img");
                        icon.className = "weather-icon";
                        icon.alt = forecast.status || "Biểu tượng thời tiết";
                        icon.loading = "lazy";
                        icon.src = iconUrl(forecast) || "data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs=";
                        weather.append(icon, range);
                        const status = text(element("p", "weather-status"), forecast.status || "Chưa có mô tả");
                        const foot = element("div", "card-foot");
                        const rain = (forecast.predictability || "").trim();
                        foot.append(
                            text(element("span"), detailed
                                ? dateLabel(dateKey(forecast.date), {weekday:"long", day:"numeric", month:"short"})
                                : "Chi tiết 10 ngày ↗"),
                            text(element("span", "rain-pill"), rain ? "☂ " + rain : "Dự báo")
                        );
                        card.append(place, weather, status, foot);
                        return card;
                    }

                    function renderOverview() {
                        const query = searchInput.value.trim();
                        const visible = sortedLocations.filter((location) => {
                            const forecast = currentForecast(location, activeDate);
                            const haystack = (location.location || "") + " " +
                                (location.address || "") + " " + provinceName(location);
                            return forecast && (!query ||
                                haystack.toLocaleLowerCase("vi").includes(query.toLocaleLowerCase("vi")));
                        });
                        subtitle.textContent = activeDate
                            ? dateLabel(activeDate, {weekday:"long", day:"numeric", month:"long", year:"numeric"})
                            : "Chọn một tỉnh thành để xem dự báo";
                        const note = element("div", "results-note");
                        note.append(
                            text(element("span"), visible.length + " địa điểm"),
                            text(element("span"), "Cao nhất · Thấp nhất")
                        );
                        if (!visible.length) {
                            forecastView.replaceChildren(
                                note,
                                text(element("div", "empty"), "Không tìm thấy tỉnh thành phù hợp.")
                            );
                            return;
                        }

                        const groups = new Map();
                        visible.forEach((location) => {
                            const province = provinceName(location);
                            if (!groups.has(province)) groups.set(province, []);
                            groups.get(province).push(location);
                        });
                        const sections = [...groups].map(([province, provinceLocations]) => {
                            const section = element("section", "province-section");
                            const heading = element("div", "province-heading");
                            heading.append(
                                text(element("h3"), province),
                                text(element("span"), provinceLocations.length + " địa điểm")
                            );
                            const grid = element("div", "weather-grid");
                            provinceLocations.forEach((location) => {
                                const forecast = currentForecast(location, activeDate);
                                const card = makeWeatherCard(location, forecast, false);
                                card.tabIndex = 0;
                                card.setAttribute("role", "button");
                                card.setAttribute("aria-label", "Xem dự báo " + location.location);
                                const open = () => {
                                    selectedLocation = location;
                                    searchInput.value = "";
                                    render();
                                    document.getElementById("forecast-heading").scrollIntoView({behavior:"smooth", block:"start"});
                                };
                                card.addEventListener("click", open);
                                card.addEventListener("keydown", (event) => {
                                    if (event.key === "Enter" || event.key === " ") {
                                        event.preventDefault();
                                        open();
                                    }
                                });
                                grid.append(card);
                            });
                            section.append(heading, grid);
                            return section;
                        });
                        forecastView.replaceChildren(note, ...sections);
                    }

                    function renderDetails() {
                        const location = selectedLocation;
                        const today = currentForecast(location, activeDate) ||
                            (location.forecast || [])[0] || {};
                        const heading = document.getElementById("forecast-heading");
                        heading.textContent = "Dự báo tại " + (location.location || location.address);
                        subtitle.textContent = "Thời tiết từng ngày, dễ dàng lên kế hoạch";
                        const header = element("div", "detail-head");
                        const title = element("div", "detail-title");
                        const icon = document.createElement("img");
                        icon.className = "detail-icon";
                        icon.alt = today.status || "Thời tiết";
                        icon.src = iconUrl(today) || "data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs=";
                        title.append(icon);
                        const nameGroup = element("div");
                        nameGroup.append(
                            text(element("h2"), location.location || "Tỉnh thành"),
                            text(element("p"), location.address || "Dự báo thời tiết 10 ngày")
                        );
                        title.append(nameGroup);
                        const back = text(element("button", "back-button"), "← Tất cả tỉnh thành");
                        back.type = "button";
                        back.addEventListener("click", () => {
                            selectedLocation = null;
                            render();
                        });
                        header.append(title, back);

                        const current = location.current_weather || {};
                        const metrics = element("div", "detail-current");
                        [
                            ["Thời tiết hiện tại", (current.temperature || "—") + "° · " + (current.status || "—")],
                            ["Cảm giác", (current.real_feel || "—") + "°"],
                            ["Độ ẩm", current.humidity || "—"],
                            ["Chất lượng không khí", current.air_quality || "—"]
                        ].forEach(([label, value]) => {
                            const metric = element("div", "metric");
                            metric.append(text(element("span", "metric-label"), label),
                                text(element("span", "metric-value"), value));
                            metrics.append(metric);
                        });
                        const grid = element("div", "weather-grid detail-grid");
                        const forecasts = [...(location.forecast || [])].sort((a, b) =>
                            dateKey(a.date).localeCompare(dateKey(b.date))
                        );
                        forecasts.forEach((forecast) => grid.append(makeWeatherCard(location, forecast, true)));
                        if (!forecasts.length) {
                            grid.append(text(element("div", "empty"), "Chưa có dữ liệu dự báo cho địa điểm này."));
                        }
                        forecastView.replaceChildren(header, metrics, grid);
                    }

                    function render() {
                        renderDates();
                        if (selectedLocation) renderDetails();
                        else {
                            document.getElementById("forecast-heading").textContent = "Thời tiết theo tỉnh thành";
                            renderOverview();
                        }
                    }
                    searchInput.addEventListener("input", () => {
                        selectedLocation = null;
                        render();
                    });
                    render();
                })();
            </script>""",
        ])

    output.append("</main></body></html>")
    return "".join(output)


class WeatherHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404, "Không tìm thấy trang")
            return

        try:
            page = render_page(read_weather())
            status = 200
        except (HTTPError, URLError, TimeoutError, OSError, JSONDecodeError, ValueError) as exc:
            page = render_page([], f"Không thể tải dữ liệu thời tiết: {exc}")
            status = 502

        body = page.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string, *args):
        print(f"{self.address_string()} - {format_string % args}")


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), WeatherHandler)
    print(f"Trang dự báo thời tiết đang chạy tại http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐang dừng máy chủ...")
    finally:
        server.server_close()