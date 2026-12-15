(function () {
    var css =
        "@media(max-width:860px){" +
        "body{padding-bottom:84px}" +
        "main{width:100%;min-width:0;padding:16px!important}" +
        "h1{font-size:26px!important}" +
        ".grid4{grid-template-columns:1fr 1fr!important}" +
        ".grid3{grid-template-columns:1fr!important}" +
        ".card{overflow-x:auto}" +
        ".card .big{font-size:26px!important}" +
        ".group-body{flex-wrap:wrap}" +
        ".bars{gap:6px!important}" +
        "table{min-width:420px}" +
        ".tabbar{display:flex!important}" +
        "}" +
        ".tabbar{display:none;position:fixed;left:12px;right:12px;bottom:12px;z-index:50;" +
        "background:#fff;border:1px solid #EDE6F2;border-radius:20px;padding:6px;" +
        "box-shadow:0 6px 24px rgba(37,27,50,.12);gap:4px}" +
        ".tabbar a{flex:1;display:flex;flex-direction:column;align-items:center;gap:2px;" +
        "padding:8px 4px;border-radius:14px;text-decoration:none;color:#746782;font-size:11px;font-weight:600}" +
        ".tabbar a span{font-size:18px;line-height:1}" +
        ".tabbar a.on{background:#F1E8FA;color:#633197}" +
        ".sheet{display:none;position:fixed;inset:0;z-index:60;background:rgba(37,27,50,.35)}" +
        ".sheet.open{display:block}" +
        ".sheet div{position:absolute;left:12px;right:12px;bottom:96px;background:#fff;border-radius:20px;padding:10px}" +
        ".sheet a{display:block;padding:14px 16px;border-radius:12px;color:#251B32;text-decoration:none;font-size:15px;font-weight:500}" +
        ".sheet a:active{background:#F1E8FA}";

    var style = document.createElement("style");
    style.textContent = css;
    document.head.appendChild(style);

    var path = location.pathname;
    var active = "more";
    if (path === "/") active = "home";
    else if (path === "/students-page" || path === "/add-student-page") active = "students";
    else if (path === "/attendance-page") active = "marks";

    var tabs = [
        ["home", "/", "🏠", "Главная"],
        ["students", "/students-page", "👥", "Студенты"],
        ["marks", "/attendance-page", "✅", "Отметки"]
    ];

    var bar = document.createElement("nav");
    bar.className = "tabbar";
    bar.innerHTML =
        tabs.map(function (t) {
            return '<a href="' + t[1] + '" class="' + (active === t[0] ? "on" : "") + '"><span>' + t[2] + "</span>" + t[3] + "</a>";
        }).join("") +
        '<a href="#" id="moreBtn" class="' + (active === "more" ? "on" : "") + '"><span>⋯</span>Ещё</a>';

    var sheet = document.createElement("div");
    sheet.className = "sheet";
    sheet.innerHTML =
        "<div>" +
        '<a href="/groups-page">Группы</a>' +
        '<a href="/journal-page">Журнал</a>' +
        '<a href="/reports-page">Отчёты</a>' +
        '<a href="/notifications-page">Уведомления</a>' +
        '<a href="/settings-page">Настройки</a>' +
        '<a href="/logout">Выйти</a>' +
        "</div>";

    document.body.appendChild(sheet);
    document.body.appendChild(bar);

    document.getElementById("moreBtn").addEventListener("click", function (e) {
        e.preventDefault();
        sheet.classList.toggle("open");
    });
    sheet.addEventListener("click", function (e) {
        if (e.target === sheet) sheet.classList.remove("open");
    });
})();