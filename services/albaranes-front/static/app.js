// static/app.js
//
// Portal de revisión — interacciones del detalle editable:
//   - Selector de contrato cuando hay varios (y sincronía con el botón
//     "Abrir contrato en SharePoint" de la cabecera).
//   - Edición inline de líneas: el <tbody> viene PRE-RENDERIZADO desde
//     el servidor para mezclar datos extraídos y valorados. El JS solo
//     añade/elimina filas y recolecta para guardar.
//   - Guardar/Aprobar contra PUT /api/documents/{id}.
//   - Botones "Guardar y volver a buscar" / "Solo volver a buscar"
//     dentro del alert amarillo cuando hay 0 contratos.
//
// Los inputs con data-field terminado en '_display' son read-only y
// reflejan valores valorados (unidad, precio_unitario del contrato).
// NO se envían al backend: collectLines() los ignora.

(function () {
    "use strict";

    // --------------------------------------------------------------- //
    // Mapa de PDFs por contrato (solo si hay varios)
    // --------------------------------------------------------------- //
    let contratosPdfMap = {};
    const pdfMapTag = document.getElementById("contratos-pdf-map");
    if (pdfMapTag) {
        try {
            const pairs = JSON.parse(pdfMapTag.textContent) || [];
            if (Array.isArray(pairs)) {
                contratosPdfMap = Object.fromEntries(pairs);
            } else if (pairs && typeof pairs === "object") {
                contratosPdfMap = pairs;
            }
        } catch (exc) {
            console.warn("No se pudo parsear contratos-pdf-map:", exc);
            contratosPdfMap = {};
        }
    }

    function findHeaderContratoBtn() {
        const anchors = document.querySelectorAll(".header-actions a");
        for (let i = 0; i < anchors.length; i++) {
            const text = (anchors[i].textContent || "").trim();
            if (text === "Abrir contrato en SharePoint") {
                return anchors[i];
            }
        }
        return null;
    }

    // El antiguo wireContratoSelector (que manejaba el <select> del caso
    // "varios contratos") queda sustituido por wireContratoCombo(), montado
    // al final del bloque de edición: un combo único con autocompletar
    // (contratos detectados + «Sin contrato») que guarda y re-valora al
    // cambiar. Se inicializa allí porque necesita documentId, collectPayload
    // y triggerValuate, definidos dentro de ese bloque.

    // --------------------------------------------------------------- //
    // Edición de líneas del albarán (solo en vista merge)
    // --------------------------------------------------------------- //
    const dataTag = document.getElementById("document-data");
    if (!dataTag) {
        return; // vista read-only de proveedor
    }

    const linesTable = document.getElementById("lines-table");
    const linesBody = linesTable ? linesTable.querySelector("tbody") : null;
    if (!linesBody) return;

    const documentId =
        (dataTag.dataset && dataTag.dataset.documentId) ||
        window.reviewDocumentId ||
        (function () {
            try { return JSON.parse(dataTag.textContent).id; } catch (_) { return null; }
        })();

    // Datos completos del documento (JSON incrustado). F-065 R1: el PUT de la
    // cabecera ya NO reenvía las blancas (el backend ignora las líneas); de
    // aquí se lee, p. ej., cuántas filas tocadas a mano conservará
    // revalorar (n_filas_manuales, R22; F-106 R30).
    let DOC_DATA = {};
    try { DOC_DATA = JSON.parse(dataTag.textContent) || {}; } catch (_) { DOC_DATA = {}; }
    window.__documentData = DOC_DATA;

    const addLineBtn = document.getElementById("add-line-btn");
    const undoBtn = document.getElementById("undo-btn");
    const saveBtn = document.getElementById("save-btn");
    const approveBtn = document.getElementById("approve-btn");
    const valuateBtn = document.getElementById("valuate-btn");
    const valuateStatus = document.getElementById("valuate-status");
    const saveAndRefetchBtn = document.getElementById("save-and-refetch-btn");
    const refetchOnlyBtn = document.getElementById("refetch-only-btn");
    const refetchStatus = document.getElementById("refetch-status");

    // --------------------------------------------------------------- //
    // F-116 R24, R27 (D3 = a) · la Cola de escritura de la ficha: TODA
    // petición que escribe (PUT, POST, PATCH, DELETE) espera a que termine
    // la anterior y sale en el orden en que se pidió; los GET no esperan.
    // Así el autoguardado (al salir de un campo) y los botones no se pisan:
    // el ``blur`` encola su PATCH antes de que corra el ``click`` que lo
    // provocó (R25). Se instala envolviendo ``fetch`` (``globalThis`` es
    // ``window`` en el navegador): entran sin tocarlas todas las vías de la
    // ficha y el deshacer global. Solo en la ficha editable.
    // --------------------------------------------------------------- //
    function _estadoCola() {
        if (!globalThis.__colaEscrituras) {
            globalThis.__colaEscrituras = { cola: Promise.resolve(), pendientes: 0, red: null };
        }
        return globalThis.__colaEscrituras;
    }

    // El ``fetch`` de verdad (sin la Cola): lo usan las tareas de la Cola,
    // que si llamaran al envuelto se esperarían a sí mismas.
    function fetchRed(url, init) {
        const red = _estadoCola().red;
        return red ? red(url, init) : fetch(url, init);
    }

    // Pone ``tarea`` (función que devuelve un valor o una promesa) al final
    // de la Cola y devuelve su resultado. Un fallo no rompe la cadena.
    function encolar(tarea) {
        const estado = _estadoCola();
        estado.pendientes += 1;
        const resultado = estado.cola.then(function () { return tarea(); });
        const hecho = function () { estado.pendientes -= 1; };
        estado.cola = resultado.then(hecho, hecho);
        return resultado;
    }

    function hayEscriturasEnCurso() {
        return _estadoCola().pendientes > 0;
    }

    function instalarColaEscrituras() {
        const estado = _estadoCola();
        if (estado.red) { return; }
        const red = globalThis.fetch.bind(globalThis);
        estado.red = red;
        globalThis.fetch = function (url, init) {
            const metodo = String((init && init.method) || "GET").toUpperCase();
            if (metodo === "GET" || metodo === "HEAD") { return red(url, init); }
            return encolar(function () { return red(url, init); });
        };
        // R27 (D6 = a): salir o recargar con escrituras sin terminar pide la
        // confirmación nativa del navegador.
        window.addEventListener("beforeunload", function (ev) {
            if (!hayEscriturasEnCurso()) { return; }
            ev.preventDefault();
            ev.returnValue = "";
        });
    }

    // R12: solo la ficha editable trae ``#autoguardado-estado``.
    if (document.getElementById("autoguardado-estado")) { instalarColaEscrituras(); }

    // --------------------------------------------------------------- //
    // Renumerar la columna '#' tras añadir/eliminar filas.
    // --------------------------------------------------------------- //
    function reindexRows() {
        const rows = linesBody.querySelectorAll("tr");
        rows.forEach(function (row, idx) {
            const first = row.querySelector("td");
            if (first) first.textContent = String(idx + 1);
        });
    }

    // --------------------------------------------------------------- //
    // Conciliacion editable.
    //
    // El badge Contrato/Nueva de la fila de conciliacion es un boton que
    // revela un <select> con las lineas del contrato (+ opcion "Nueva").
    // Al elegir una opcion se hace PATCH al endpoint de override y se
    // recarga la pagina para reflejar precio/importe/badge actualizados.
    // (La correccion vive hasta el proximo "Valorar ahora").
    // --------------------------------------------------------------- //
    linesBody.addEventListener("click", function (evt) {
        const btn = evt.target.closest
            ? evt.target.closest(".js-concilia-edit")
            : null;
        if (!btn) return;
        const row = btn.closest("tr.conciliacion-row");
        if (!row) return;
        const combo = row.querySelector(".js-concilia-combo");
        if (!combo) return;
        // TANDA 2B: el combo de línea de contrato está OCULTO por defecto
        // (concepto a una sola línea). El ✎ lo abre/cierra; al abrir, foco.
        const willOpen = !combo.classList.contains("is-open");
        combo.classList.toggle("is-open", willOpen);
        if (willOpen) {
            const inp = combo.querySelector(".combo-input");
            if (inp) { inp.focus(); }
        }
    });

    // Boton "Borrar" de la fila salmon: elimina DEFINITIVAMENTE la
    // conciliacion (la salmon desaparece y reaparece el "+"). La linea
    // deja de contar en el total y no se llevara a Sigrid. DELETE + recarga.
    linesBody.addEventListener("click", async function (evt) {
        const btn = evt.target.closest
            ? evt.target.closest(".js-concilia-remove")
            : null;
        if (!btn) return;
        const row = btn.closest("tr.conciliacion-row");
        if (!row) return;
        const vid = row.dataset.forValuationLineId;
        if (!vid) return;
        if (!window.confirm(
            "¿Borrar esta línea? Dejará de contar en el total y no se " +
            "llevará a Sigrid. Reaparecerá el botón + para volver a traerla."
        )) return;
        btn.disabled = true;
        try {
            const resp = await fetch(
                `/api/documents/${documentId}/lines/${vid}/conciliacion`,
                { method: "DELETE" }
            );
            if (!resp.ok) {
                let msg = "No se pudo borrar la línea.";
                try {
                    const j = await resp.json();
                    if (j && j.detail) msg = j.detail;
                } catch (e) { /* sin cuerpo JSON */ }
                window.alert(msg);
                btn.disabled = false;
                return;
            }
            window.location.reload();
        } catch (e) {
            window.alert("Error de red borrando la línea.");
            btn.disabled = false;
        }
    });

    // F-065 R15: «Desbloquear» una fila guardada (con su «Deshacer»).
    linesBody.addEventListener("click", async function (evt) {
        const btn = evt.target.closest
            ? evt.target.closest(".js-desbloquear")
            : null;
        if (!btn) return;
        const vid = btn.dataset.valuationLineId;
        btn.disabled = true;
        try {
            const resp = await fetch(
                `/api/documents/${documentId}/lines/${vid}/desbloquear`,
                { method: "POST" }
            );
            if (resp.ok) {
                window.location.reload();
                return;
            }
            let msg = "No se pudo desbloquear la línea.";
            try {
                const j = await resp.json();
                if (j && j.detail) msg = j.detail;
            } catch (e) { /* sin cuerpo JSON */ }
            window.alert(msg);
            btn.disabled = false;
        } catch (e) {
            window.alert("Error de red desbloqueando la línea.");
            btn.disabled = false;
        }
    });

    linesBody.addEventListener("change", async function (evt) {
        const sel = evt.target.closest
            ? evt.target.closest(".js-concilia-select")
            : null;
        if (!sel) return;
        const vid = sel.dataset.vid;
        const value = sel.value;
        if (!vid || !value) return;
        const body = (value === "nueva")
            ? { mode: "nueva" }
            : { mode: "contract_line", matched_contrato_line_id: Number(value) };
        sel.disabled = true;
        try {
            const resp = await fetch(
                `/api/documents/${documentId}/lines/${vid}/conciliacion`,
                {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(body),
                }
            );
            if (!resp.ok) {
                let msg = "No se pudo aplicar la conciliacion.";
                try {
                    const j = await resp.json();
                    if (j && j.detail) msg = j.detail;
                } catch (e) { /* sin cuerpo JSON */ }
                window.alert(msg);
                sel.disabled = false;
                return;
            }
            window.location.reload();
        } catch (e) {
            window.alert("Error de red aplicando la conciliacion.");
            sel.disabled = false;
        }
    });

    // --------------------------------------------------------------- //
    // "Traer linea de contrato" a una linea NO casada (boton + en la
    // celda del numero). Inyecta una fila salmon con un desplegable de
    // lineas de contrato (construido del JSON embebido). Al elegir, hace
    // POST al endpoint by-merge que CREA la valoracion de esa linea con la
    // linea de contrato elegida (precio del contrato). Recarga al terminar.
    // --------------------------------------------------------------- //
    let CONTRATO_LINES = [];
    try {
        const _clEl = document.getElementById("contrato-lines-json");
        if (_clEl) CONTRATO_LINES = JSON.parse(_clEl.textContent || "[]");
    } catch (e) { CONTRATO_LINES = []; }

    // ----------------------------------------------------------------- //
    // Combo type-ahead LOCAL para elegir linea de contrato escribiendo
    // (filtra CONTRATO_LINES por parecido de string, sin red). Reutiliza
    // el CSS .combo/.combo-panel/.combo-item de los combos proveedor/obra.
    // No concilia el mismo: al elegir, fija el <select> oculto que le
    // pasamos y dispara su "change", de modo que los handlers PATCH/POST
    // existentes siguen siendo los unicos que tocan el backend.
    // ----------------------------------------------------------------- //
    function _normLine(s) {
        return (s == null ? "" : String(s))
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "");
    }

    // (F-141 R15) Dónde busca el filtro de una línea de contrato: su partida
    // (cod y código completo), su descripción y el nombre de la partida, sin
    // acentos ni mayúsculas. El combo de «Origen ✎» busca en la etiqueta, que
    // ya lleva ese nombre (R14).
    function textoBusquedaLinea(cl) {
        return _normLine([cl.part, cl.partMostrada, cl.desc, cl.nombrePartida]
            .filter(function (x) { return x; }).join(" "));
    }

    function _scrollActive(panel) {
        const el = panel.querySelector(".combo-item.active");
        if (el && el.scrollIntoView) { el.scrollIntoView({ block: "nearest" }); }
    }

    function makeLineCombo(opts) {
        // Combo de UNA pieza: casilla que al enfocar/clicar abre un panel
        // con TODAS las lineas de contrato; al escribir deja solo las que
        // contienen el texto (sin acentos, por palabras); al elegir, fija
        // el <select> oculto y dispara su "change" (PATCH/POST intactos).
        // El panel va FIXED (posicionado por JS) porque la tabla de lineas
        // tiene scroll horizontal y un panel absoluto se recortaria.
        const wrap = document.createElement("div");
        wrap.className = "combo combo-lines";
        const input = document.createElement("input");
        input.type = "text";
        input.className = "combo-input";
        input.setAttribute("autocomplete", "off");
        input.placeholder = opts.placeholder ||
            "Escribe o despliega para elegir linea…";
        const panel = document.createElement("div");
        panel.className = "combo-panel";
        panel.hidden = true;
        wrap.appendChild(input);
        wrap.appendChild(panel);

        let shown = [];
        let activeIdx = -1;
        let repos = null;

        function place() {
            const r = input.getBoundingClientRect();
            panel.style.top = (r.bottom + 4) + "px";
            panel.style.left = r.left + "px";
            panel.style.minWidth = Math.max(r.width, 360) + "px";
            panel.style.maxWidth = "720px";
        }

        function close() {
            panel.hidden = true;
            activeIdx = -1;
            if (repos) {
                window.removeEventListener("scroll", repos, true);
                window.removeEventListener("resize", repos);
                repos = null;
            }
        }

        function pick(item) {
            input.value = item.label;
            close();
            opts.onPick(item.value);
        }

        function render() {
            panel.innerHTML = "";
            if (!shown.length) {
                const d = document.createElement("div");
                d.className = "combo-msg";
                d.textContent = "Sin coincidencias";
                panel.appendChild(d);
            } else {
                shown.forEach(function (it, i) {
                    const d = document.createElement("div");
                    d.className =
                        "combo-item" + (i === activeIdx ? " active" : "");
                    d.textContent = it.label;
                    d.addEventListener("mousedown", function (e) {
                        e.preventDefault();
                        pick(it);
                    });
                    panel.appendChild(d);
                });
            }
            panel.hidden = false;
            place();
            if (!repos) {
                // El panel va FIXED, así que si la página/tabla de detrás
                // se desplaza hay que cerrarlo (se desancla del input).
                // PERO el scroll DENTRO del propio panel (rueda o arrastre
                // del slider) NO debe cerrarlo: antes lo hacía y por eso el
                // desplegable no se podía scrollear de ninguna forma.
                repos = function (e) {
                    if (e && e.type === "scroll" && e.target &&
                        panel.contains(e.target)) {
                        return;  // scroll interno: dejar scrollear
                    }
                    close();
                };
                window.addEventListener("scroll", repos, true);
                window.addEventListener("resize", repos);
            }
        }

        function open() {
            const tokens = _normLine(input.value).split(/\s+/).filter(Boolean);
            const matches = (opts.lines || []).filter(function (l) {
                if (!tokens.length) { return true; }
                const nl = _normLine(l.label);
                return tokens.every(function (t) { return nl.indexOf(t) !== -1; });
            }).map(function (l) {
                return { value: String(l.id), label: l.label };
            });
            shown = [];
            if (opts.nuevaValue) {
                shown.push({
                    value: opts.nuevaValue,
                    label: opts.nuevaLabel || "➕ Nueva",
                });
            }
            shown = shown.concat(matches);
            activeIdx = -1;
            render();
        }

        input.addEventListener("focus", open);
        input.addEventListener("click", open);
        input.addEventListener("input", open);
        input.addEventListener("keydown", function (e) {
            if (panel.hidden) {
                if (e.key === "ArrowDown" || e.key === "Enter") { open(); }
                return;
            }
            if (e.key === "ArrowDown") {
                e.preventDefault();
                activeIdx = Math.min(activeIdx + 1, shown.length - 1);
                render(); _scrollActive(panel);
            } else if (e.key === "ArrowUp") {
                e.preventDefault();
                activeIdx = Math.max(activeIdx - 1, 0);
                render(); _scrollActive(panel);
            } else if (e.key === "Enter") {
                e.preventDefault();
                if (activeIdx >= 0 && shown[activeIdx]) { pick(shown[activeIdx]); }
            } else if (e.key === "Escape") {
                close();
            }
        });
        document.addEventListener("click", function (e) {
            if (!wrap.contains(e.target)) { close(); }
        });
        return wrap;
    }

    // Monta el combo de busqueda en TODAS las filas salmon ya conciliadas
    // (sustituye el <select> de cambiar conciliacion, que queda oculto como
    // contenedor de valor). Asi cada linea salmon tiene su casilla.
    function initConciliaCombos() {
        const sels = document.querySelectorAll(".js-concilia-select");
        Array.prototype.forEach.call(sels, function (sel) {
            if (sel.dataset.comboReady) { return; }
            sel.dataset.comboReady = "1";
            sel.hidden = true;
            const combo = makeLineCombo({
                lines: CONTRATO_LINES,
                nuevaValue: "nueva",
                nuevaLabel: "➕ Nueva (con los valores actuales de la fila)",
                onPick: function (value) {
                    sel.value = value;
                    sel.dispatchEvent(new Event("change", { bubbles: true }));
                },
            });
            combo.classList.add("js-concilia-combo");
            sel.insertAdjacentElement("beforebegin", combo);
        });
    }
    initConciliaCombos();

    document.addEventListener("click", function (evt) {
        const btn = evt.target.closest ? evt.target.closest(".js-add-concilia") : null;
        if (!btn) return;
        const tr = btn.closest("tr");
        if (!tr) return;
        const mergeId = tr.dataset.lineId;
        if (!mergeId) return;
        // Toggle: si ya hay una fila "add" justo debajo, la quitamos.
        const next = tr.nextElementSibling;
        if (next && next.classList.contains("concilia-add")) { next.remove(); return; }

        const row = document.createElement("tr");
        row.className = "conciliacion-row concilia-add";
        const td1 = document.createElement("td");
        td1.className = "concilia-td";
        const badge = document.createElement("span");
        badge.className = "concilia-badge concilia-badge-assigned";
        badge.textContent = "Traer";
        td1.appendChild(badge);
        const td2 = document.createElement("td");
        td2.className = "concilia-td";
        td2.colSpan = 8;
        const sel = document.createElement("select");
        sel.className = "concilia-select js-add-concilia-select";
        sel.dataset.mergeId = mergeId;
        const opt0 = document.createElement("option");
        opt0.value = ""; opt0.disabled = true; opt0.selected = true;
        opt0.textContent = "— elegir línea de contrato —";
        sel.appendChild(opt0);
        // Opcion "Nueva": copia la linea blanca del albaran (salmon Nueva,
        // como si la hubiera generado el valorador sin match de contrato).
        const optNueva = document.createElement("option");
        optNueva.value = "__nueva__";
        optNueva.textContent = "➕ Nueva (copiar línea del albarán)";
        sel.appendChild(optNueva);
        if (!CONTRATO_LINES.length) {
            const o = document.createElement("option");
            o.value = ""; o.disabled = true;
            o.textContent = "(sin lineas de contrato; selecciona un contrato primero)";
            sel.appendChild(o);
        }
        CONTRATO_LINES.forEach(function (cl) {
            const o = document.createElement("option");
            o.value = String(cl.id);
            o.textContent = cl.label;
            sel.appendChild(o);
        });
        sel.hidden = true;  // contenedor de valor
        const addCombo = makeLineCombo({
            lines: CONTRATO_LINES,
            nuevaValue: "__nueva__",
            nuevaLabel: "➕ Nueva (copiar línea del albarán)",
            onPick: function (value) {
                sel.value = value;
                sel.dispatchEvent(new Event("change", { bubbles: true }));
            },
        });
        td2.appendChild(addCombo);
        td2.appendChild(sel);
        row.appendChild(td1);
        row.appendChild(td2);
        tr.insertAdjacentElement("afterend", row);
        addCombo.querySelector(".combo-input").focus();
    });

    document.addEventListener("change", async function (evt) {
        const sel = evt.target.closest ? evt.target.closest(".js-add-concilia-select") : null;
        if (!sel) return;
        const mergeId = sel.dataset.mergeId;
        const value = sel.value;
        if (!mergeId || !value) return;
        const body = (value === "__nueva__")
            ? { mode: "nueva" }
            : { mode: "contract_line", matched_contrato_line_id: Number(value) };
        sel.disabled = true;
        try {
            const resp = await fetch(
                `/api/documents/${documentId}/lines/by-merge/${mergeId}/conciliacion`,
                {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(body),
                }
            );
            if (!resp.ok) {
                let msg = "No se pudo traer la linea de contrato.";
                try { const j = await resp.json(); if (j && j.detail) msg = j.detail; } catch (e) {}
                window.alert(msg); sel.disabled = false; return;
            }
            window.location.reload();
        } catch (e) {
            window.alert("Error de red trayendo la linea de contrato.");
            sel.disabled = false;
        }
    });

    // --------------------------------------------------------------- //
    // Acciones MASIVAS sobre las conciliaciones (jun 2026).
    //
    // - "Borrar casadas": borra TODAS las líneas casadas (salmon Sigrid y
    //   Nueva) reutilizando el DELETE individual, en serie para no
    //   machacar el backend. Al acabar recarga.
    // - "Copiar sin casar → Nueva": para cada línea del albarán SIN
    //   conciliación (las que muestran el botón +), crea su salmon
    //   «Nueva» copiando la línea blanca (mismo POST {mode:"nueva"} que
    //   el + → Nueva individual).
    // Ambas piden confirmación con el nº de líneas afectadas e informan
    // del progreso en el propio botón.
    // --------------------------------------------------------------- //
    const bulkDeleteBtn = document.getElementById("bulk-delete-btn");
    const bulkCopyBtn = document.getElementById("bulk-copy-btn");

    function collectVidsCasadas() {
        // Filas salmon reales (excluye la fila temporal del "+", que es
        // .concilia-add y no lleva valuation_line_id).
        const out = [];
        linesBody.querySelectorAll(
            "tr.conciliacion-row[data-for-valuation-line-id]"
        ).forEach(function (row) {
            if (row.classList.contains("concilia-add")) return;
            // F-065 R14: una fila guardada no se borra (se salta).
            if (row.getAttribute("data-bloqueada") === "1") return;
            const vid = (row.dataset.forValuationLineId || "").trim();
            if (vid) out.push(vid);
        });
        return out;
    }

    function collectMergeIdsSinCasar() {
        // Las líneas SIN conciliación son las que tienen el botón "+"
        // (ahora en la tabla blanca de solo lectura, fuera de linesBody).
        const out = [];
        document.querySelectorAll(".js-add-concilia").forEach(function (btn) {
            const tr = btn.closest("tr");
            const mergeId = tr ? (tr.dataset.lineId || "").trim() : "";
            if (mergeId) out.push(mergeId);
        });
        return out;
    }

    async function runBulk(btn, items, labelProgress, worker) {
        btn.disabled = true;
        const originalText = btn.textContent;
        let failures = 0;
        for (let i = 0; i < items.length; i++) {
            btn.textContent = labelProgress + " " + (i + 1) + "/" + items.length + "…";
            try {
                const ok = await worker(items[i]);
                if (!ok) failures++;
            } catch (e) {
                failures++;
            }
        }
        if (failures) {
            window.alert(
                "Terminado con " + failures + " error(es) de " + items.length +
                ". Se recargará para reflejar lo aplicado."
            );
        }
        window.location.reload();
        // Por si la recarga tarda: restaurar estado visual.
        btn.textContent = originalText;
    }

    if (bulkDeleteBtn) {
        bulkDeleteBtn.addEventListener("click", async function () {
            const vids = collectVidsCasadas();
            // F-065 R14: las filas guardadas se saltan y se dice cuántas.
            const guardadas = linesBody.querySelectorAll(
                'tr.conciliacion-row[data-bloqueada="1"]'
            ).length;
            const saltan = guardadas
                ? " Se saltan " + guardadas + " línea(s) guardadas (desbloquéalas para borrarlas)."
                : "";
            if (!vids.length) {
                window.alert("No hay líneas casadas que borrar." + saltan);
                return;
            }
            if (!window.confirm(
                "¿Borrar las " + vids.length + " línea(s) casada(s) (Contrato y " +
                "Nueva)? Dejarán de contar en el total y reaparecerá el botón " +
                "+ en cada línea." + saltan
            )) return;
            await runBulk(bulkDeleteBtn, vids, "Borrando", async function (vid) {
                const resp = await fetch(
                    `/api/documents/${documentId}/lines/${vid}/conciliacion`,
                    { method: "DELETE" }
                );
                return resp.ok;
            });
        });
    }

    // F-051 (R16, R17): «Almacén a todas las líneas». Confirma con el
    // número de líneas que PERDERÁN su partida (data-con-partida) y queda
    // en el historial («Deshacer» del albarán).
    const almacenTodasBtn = document.getElementById("almacen-todas-btn");
    if (almacenTodasBtn) {
        almacenTodasBtn.addEventListener("click", async function () {
            const conPartida = parseInt(
                almacenTodasBtn.dataset.conPartida || "0", 10
            ) || 0;
            const aviso = conPartida > 0
                ? conPartida + " línea(s) perderán su partida. "
                : "Ninguna línea tiene partida ahora mismo. ";
            if (!window.confirm(
                "¿Pasar TODAS las líneas a almacén (sin partida)? " + aviso +
                "Las líneas de Sigrid seguirán siendo de Sigrid. Podrás " +
                "deshacerlo con «Deshacer»."
            )) return;
            almacenTodasBtn.disabled = true;
            try {
                const resp = await fetch(
                    `/api/documents/${documentId}/almacen-todas`,
                    { method: "POST" }
                );
                if (!resp.ok) {
                    // F-053 R25: con alta en Sigrid bloqueante llega el aviso (409).
                    let msg = "No se pudo pasar el albarán a almacén.";
                    try { const j = await resp.json(); if (j && j.detail) msg = j.detail; } catch (e) {}
                    window.alert(msg);
                    almacenTodasBtn.disabled = false;
                    return;
                }
                // F-065 R14: las filas guardadas se saltan; se dice cuántas.
                let saltadas = 0;
                try { saltadas = (await resp.json()).saltadas || 0; } catch (e) {}
                if (saltadas) {
                    window.alert(
                        saltadas + " línea(s) guardadas no se han pasado a almacén " +
                        "(desbloquéalas para hacerlo)."
                    );
                }
                window.location.reload();
            } catch (e) {
                window.alert("Error de red pasando el albarán a almacén.");
                almacenTodasBtn.disabled = false;
            }
        });
    }

    if (bulkCopyBtn) {
        bulkCopyBtn.addEventListener("click", async function () {
            const mergeIds = collectMergeIdsSinCasar();
            if (!mergeIds.length) {
                window.alert("No hay líneas sin casar: todas tienen ya su línea de contrato.");
                return;
            }
            if (!window.confirm(
                "¿Crear una línea «Nueva» para las " + mergeIds.length +
                " línea(s) sin casar, copiando la línea blanca leída por la IA?"
            )) return;
            await runBulk(bulkCopyBtn, mergeIds, "Copiando", async function (mergeId) {
                const resp = await fetch(
                    `/api/documents/${documentId}/lines/by-merge/${mergeId}/conciliacion`,
                    {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ mode: "nueva" }),
                    }
                );
                return resp.ok;
            });
        });
    }

    // --------------------------------------------------------------- //
    // Edición de la fila salmon (jun 2026): la línea que se insertará
    // como albarán en Sigrid.
    //
    // - Todos los campos editables (inputs .js-cedit).
    // - El importe (cant × precio) se refresca en vivo.
    // - Al guardar: PATCH /lines/{vid}/conciliacion y recarga.
    // - Si cambian imputación, unidad o precio (data-identity) en una
    //   fila SIGRID, el backend la convierte a NUEVA conservando el
    //   resto de campos; se avisa con un confirm antes.
    // --------------------------------------------------------------- //
    function parseNumEs(value) {
        const s = String(value || "").trim();
        if (!s) return null;
        const n = parseFloat(s.replace(/\./g, function (m, off, str) {
            // "1.234,56" → quitar puntos de miles solo si hay coma
            return str.indexOf(",") !== -1 ? "" : m;
        }).replace(",", "."));
        return isNaN(n) ? null : n;
    }

    // --------------------------------------------------------------- //
    // Combo de PARTIDA de la fila (F-065 R27).
    //
    // Ofrece «Almacén (sin partida)» primero y las partidas HOJA del
    // presupuesto de la OBRA en Sigrid (GET /api/sigrid/partidas?obra=, una
    // carga por ficha), con filtro por código y por descripción agregada.
    // Solo admite valores de la lista: un texto que no es de la lista no se
    // guarda (al salir vuelve al que tenía). Obra sin partidas ⇒ solo
    // «Almacén»; Sigrid no responde ⇒ solo «Almacén» y el aviso. Elegir una
    // partida solo cambia la partida (la fila sigue Contrato si es la de su
    // línea de contrato; si no, pasa a Nueva al guardar, R25): ya NO reapunta
    // la línea de contrato (eso es solo «Origen ✎», R28). Teclado: flechas,
    // Enter elige, Esc cierra y deshace lo tecleado.
    // --------------------------------------------------------------- //
    // F-098 R14, R18, R20: cada hoja trae su cod (``code``, lo que se guarda),
    // su código completo (lo que se pinta, ``CD.99.01.64``) y su capítulo; la
    // etiqueta es «completo · descripción agregada» y, si el cod se repite en
    // la obra, lo dice. Una sv4 sin F-098 (sin esos campos): el cod como
    // completo y sin capítulos. Capítulo nulo ⇒ «» (su chip, «Sin capítulo»).
    function partidasDeRespuesta(data) {
        if (!data || data.ok === false) { return { items: [], capitulos: [], error: true }; }
        const items = (data.items || []).map(function (p) {
            const completo = p.codigo_completo || p.codigo;
            const desc = p.descripcion_agregada || p.descripcion || "";
            const base = desc ? (completo + " · " + desc) : completo;
            const label = p.cod_repetido ? base + " (código repetido en la obra)" : base;
            // Se busca por la etiqueta y por el cod (no por el aviso de repetido).
            return { code: p.codigo, completo: completo, capitulo: p.capitulo == null ? "" : p.capitulo,
                     repetido: !!p.cod_repetido, label: label, norm: _normLine(base + " " + p.codigo) };
        });
        const capitulos = (data.capitulos || []).map(function (c) {
            return { codigo: c.codigo == null ? "" : c.codigo, descripcion: c.descripcion, n: c.n };
        });
        return { items: items, capitulos: capitulos, error: false };
    }

    // F-098 R16, R19: «Almacén» primero; con ``capitulo`` (``null`` = «Todas»)
    // solo sus hojas, y lo tecleado filtra por palabras como antes. Como mucho
    // 100 partidas: ``resto`` es cuántas casan y no caben.
    function opcionesPartida(items, texto, capitulo) {
        const ALMACEN = { almacen: true, code: "", label: "Almacén (sin partida)" };
        const TOPE = 100;
        const tokens = _normLine(texto).split(/\s+/).filter(Boolean);
        const casan = items.filter(function (it) {
            return (capitulo == null || it.capitulo === capitulo) &&
                tokens.every(function (t) { return it.norm.indexOf(t) !== -1; });
        });
        return { shown: [ALMACEN].concat(casan.slice(0, TOPE)), resto: Math.max(casan.length - TOPE, 0) };
    }

    // «a», «al», «alm», «almacén»… (o «Almacén (sin partida)» entero): lo
    // tecleado es «Almacén», sin acentos ni mayúsculas (R27 v3).
    function esAlmacenTecleado(texto) {
        const t = _normLine(texto).trim();
        return t !== "" && ("almacen".indexOf(t) === 0 || t.indexOf("almacen") === 0);
    }

    // La marcada al teclear (R27 v4): «Almacén» (posición 0) si es lo
    // tecleado; si no, la primera partida que coincide (posición 1: la 0 es
    // siempre «Almacén»); sin texto o sin coincidencias, ninguna (-1).
    function marcadaAlTeclear(shown, texto) {
        if (esAlmacenTecleado(texto)) { return 0; }
        return String(texto || "").trim() !== "" && shown.length > 1 ? 1 : -1;
    }

    // F-098 R22: vale vacía (almacén), un código completo o un cod de la lista.
    function partidaValida(valor, items) {
        const v = String(valor || "").trim();
        return v === "" || items.some(function (it) { return it.code === v || it.completo === v; });
    }

    // F-098 R21: lo que se manda es el cod (``99.01.64``), nunca el completo.
    // Vacía ⇒ ""; un cod de la lista, tal cual; el completo de un solo cod,
    // su cod; si no (no es de la lista o dos cods distintos comparten completo), el
    // valor: lo frena ``partidasMalas`` o lo traduce sv4 al guardar (R25).
    function codigoParaEnviar(valor, items) {
        const v = String(valor || "").trim();
        if (v === "") { return ""; }
        if (items.some(function (it) { return it.code === v; })) { return v; }
        // Hojas con ese completo, sin repetir cod (review 1: ``P4.08.05`` ×2 en la
        // 0696, mismo cod y mismo completo ⇒ el cod, nunca el completo).
        const cods = [];
        items.forEach(function (it) {
            if (it.completo === v && cods.indexOf(it.code) === -1) { cods.push(it.code); }
        });
        return cods.length === 1 ? cods[0] : v;
    }

    function siguienteActivo(actual, tecla, total) {
        if (tecla === "ArrowDown") { return Math.min(actual + 1, total - 1); }
        if (tecla === "ArrowUp") { return Math.max(actual - 1, 0); }
        return actual;
    }

    // Una carga por OBRA (la comparten todas las filas). F-065 H4: sin obra no
    // se guarda nada en caché, y si la obra cambia se vuelve a pedir.
    let _partidasObra = null;
    let _partidasObraCodigo = null;
    function cargarPartidasObra() {
        const obraEl = document.getElementById("obra_codigo");
        const obra = obraEl ? (obraEl.value || "").trim() : "";
        if (!obra) {
            return Promise.resolve({ items: [], error: false });
        }
        if (_partidasObra && _partidasObraCodigo === obra) { return _partidasObra; }
        _partidasObraCodigo = obra;
        _partidasObra = fetch(
            "/api/sigrid/partidas?obra=" + encodeURIComponent(obra),
            { headers: { "Accept": "application/json" } }
        )
            .then(function (r) { return r.json(); })
            .then(function (data) { return partidasDeRespuesta(data); })
            .catch(function () { return { items: [], error: true }; });
        return _partidasObra;
    }

    // F-098 R17: el capítulo elegido (``null`` = «Todas») vale para todos los
    // combos de la ficha y de «Dividir» y se recuerda por obra en el navegador.
    // Sin almacenamiento (o si lanza), «Todas» al abrir y compartido mientras
    // dure la ficha. Uno que ya no es de la obra cuenta como «Todas».
    let _capituloFicha = {};
    function capituloElegido(capitulos) {
        const obraEl = document.getElementById("obra_codigo");
        const obra = obraEl ? (obraEl.value || "").trim() : "";
        if (!Object.prototype.hasOwnProperty.call(_capituloFicha, obra)) {
            let leido = null;
            try { leido = window.localStorage.getItem("f098.capitulo." + obra); } catch (e) { leido = null; }
            _capituloFicha[obra] = leido;
        }
        const cap = _capituloFicha[obra];
        return capitulos.some(function (c) { return c.codigo === cap; }) ? cap : null;
    }

    function elegirCapitulo(capitulo) {
        const obraEl = document.getElementById("obra_codigo");
        const obra = obraEl ? (obraEl.value || "").trim() : "";
        _capituloFicha[obra] = capitulo;
        try {
            if (capitulo === null) {
                window.localStorage.removeItem("f098.capitulo." + obra);
            } else {
                window.localStorage.setItem("f098.capitulo." + obra, capitulo);
            }
        } catch (e) { /* sin almacenamiento: vale solo para esta ficha */ }
    }

    // ``opciones.alElegirAlmacen`` (F-065 R29): en la ventana de «Dividir»,
    // «Almacén» solo deja la partida vacía; en la fila, la manda a almacén.
    // F-098 R15–R17: encima de la lista, los chips «Todas» y uno por capítulo
    // de la obra (sin capítulos, sin barra); el elegido filtra la lista.
    function attachPartidaCombo(input, opciones) {
        if (!input || input.dataset.comboAttached) { return; }
        input.dataset.comboAttached = "1";

        const wrap = document.createElement("div");
        wrap.className = "combo combo-lines combo-partida";
        input.parentNode.insertBefore(wrap, input);
        wrap.appendChild(input);
        const panel = document.createElement("div");
        panel.className = "combo-panel";
        panel.hidden = true;
        wrap.appendChild(panel);

        let partidas = { items: [], error: false };
        let shown = [];
        let resto = 0;
        let activo = -1;
        let alAbrir = input.value;
        let repos = null;
        // R27 v5: hasta la primera respuesta, la lista dice «Cargando
        // partidas…» (y Enter no elige nada); ``abierta`` evita que una
        // respuesta que llega tarde reabra una lista ya cerrada (Esc, salir,
        // elegir).
        let cargadas = false;
        let abierta = false;
        // Mientras ``pick`` avisa del cambio (su «input»), el combo no se
        // reabre (R27 v3: antes el panel volvía, filtrado con la elegida).
        let eligiendo = false;

        function place() {
            const r = input.getBoundingClientRect();
            panel.style.top = (r.bottom + 4) + "px";
            panel.style.left = r.left + "px";
            panel.style.minWidth = Math.max(r.width, 260) + "px";
            panel.style.maxWidth = "520px";
        }
        function close() {
            panel.hidden = true;
            abierta = false;
            activo = -1;
            if (repos) {
                window.removeEventListener("scroll", repos, true);
                window.removeEventListener("resize", repos);
                repos = null;
            }
        }
        function pick(it) {
            close();
            if (it.almacen) {
                if (opciones && opciones.alElegirAlmacen) {
                    opciones.alElegirAlmacen(input);
                } else {
                    elegirAlmacen(input);
                }
                return;
            }
            // F-098 R21: se pinta el completo; el cod queda a mano en el dataset.
            input.value = it.completo || it.code;
            input.dataset.partidaCod = it.code;
            alAbrir = input.value;
            // Notifica a wireConciliaEdit: la fila queda con cambios.
            eligiendo = true;
            input.dispatchEvent(new Event("input", { bubbles: true }));
            eligiendo = false;
        }
        // F-098 R15: «Todas» + un chip por capítulo; ``mousedown`` +
        // ``preventDefault`` para que el foco siga en la casilla (como partes).
        function barraCapitulos(capitulos) {
            const actual = capituloElegido(capitulos);
            const barra = document.createElement("div");
            barra.className = "combo-chips";
            const todas = { codigo: null, texto: "Todas", title: "Todas las partidas de la obra" };
            [todas].concat(capitulos.map(function (c) {
                return { codigo: c.codigo, texto: c.codigo || "Sin capítulo",
                         title: (c.descripcion || c.codigo || "Sin capítulo") + " · " + c.n +
                             (c.n === 1 ? " partida" : " partidas") };
            })).forEach(function (c) {
                const b = document.createElement("button");
                b.type = "button";
                b.className = "chip" + (c.codigo === actual ? " on" : "");
                b.textContent = c.texto;
                b.title = c.title;
                b.addEventListener("mousedown", function (e) {
                    e.preventDefault();
                    elegirCapitulo(c.codigo);
                    filtrar(true);
                });
                barra.appendChild(b);
            });
            return barra;
        }
        function render() {
            panel.innerHTML = "";
            const capitulos = partidas.capitulos || [];
            if (cargadas && capitulos.length) { panel.appendChild(barraCapitulos(capitulos)); }
            shown.forEach(function (it, idx) {
                const d = document.createElement("div");
                d.className = "combo-item" + (idx === activo ? " active" : "");
                d.textContent = it.label;
                d.addEventListener("mousedown", function (e) {
                    e.preventDefault();
                    pick(it);
                });
                panel.appendChild(d);
            });
            if (resto > 0) {
                const d = document.createElement("div");
                d.className = "combo-msg";
                d.textContent = resto + " partidas más: escribe para afinar";
                panel.appendChild(d);
            }
            if (!cargadas || partidas.error) {
                const d = document.createElement("div");
                d.className = "combo-msg";
                d.textContent = cargadas ? "No se pudieron cargar las partidas" : "Cargando partidas…";
                panel.appendChild(d);
            }
            panel.hidden = false;
            place();
            if (!repos) {
                repos = function (e) {
                    if (e && e.type === "scroll" && e.target &&
                        panel.contains(e.target)) { return; }
                    close();
                };
                window.addEventListener("scroll", repos, true);
                window.addEventListener("resize", repos);
            }
        }
        // ``textoNuevo`` (R27 v3, v4): con otro texto la lista vuelve arriba y
        // la marcada se recalcula (``marcadaAlTeclear``: «Almacén» o la primera
        // que coincide; antes seguía marcada la misma posición, ya con otra
        // partida).
        // ``alAbrir`` (lo que vuelve con Esc o al salir con algo que no es de
        // la lista) se toma al ABRIR por foco o clic, nunca de lo que se está
        // tecleando (pasada 2, CR1: tras elegir, la lista queda cerrada con el
        // foco dentro y la tecla siguiente no es «el valor de antes»).
        function open(textoNuevo) {
            if (panel.hidden && !textoNuevo) { alAbrir = input.value; }
            abierta = true;
            if (!cargadas) { render(); }  // ya, con «Cargando partidas…»
            cargarPartidasObra().then(function (res) {
                partidas = res;
                cargadas = true;
                if (!abierta) {
                    volverSiNoVale();  // O6: se salió antes de que llegara
                    return;
                }
                filtrar(textoNuevo);
            });
        }
        // La lista con lo tecleado y el capítulo de la ficha (F-098 R16).
        function filtrar(textoNuevo) {
            const capitulos = partidas.capitulos || [];
            const capitulo = capitulos.length ? capituloElegido(capitulos) : null;
            const opciones = opcionesPartida(partidas.items, input.value, capitulo);
            shown = opciones.shown;
            resto = opciones.resto;
            if (textoNuevo) {
                activo = marcadaAlTeclear(shown, input.value);
            } else {
                activo = Math.min(activo, shown.length - 1);
            }
            render();
            if (textoNuevo) { panel.scrollTop = 0; }
        }

        input.addEventListener("focus", function () { open(false); });
        input.addEventListener("click", function () { open(false); });
        input.addEventListener("input", function () {
            marcarPartida(input, false);  // al cambiarla, fuera el rojo (R27 v5)
            if (!eligiendo && document.activeElement === input) { open(true); }
        });
        // Va ANTES que el Enter = «Guardar» de wireConciliaEdit
        // (wirePartidaCombos se llama primero).
        input.addEventListener("keydown", function (e) {
            if (e.key === "Enter") {
                // R27 v5: en la partida, Enter NUNCA guarda la fila ni acepta
                // «Dividir», esté la lista abierta, cerrada o cargando (antes,
                // con la lista aún cerrada mientras llegaban las partidas, el
                // Enter guardaba la fila con lo tecleado). Solo elige la
                // marcada; sin marcada (-1, o lista cerrada: close() la pone a
                // -1), nada (R27 v4). Para guardar: «Guardar» o Enter en otra
                // celda de la fila.
                e.preventDefault();
                e.stopImmediatePropagation();
                const elegido = shown[activo];
                if (elegido) { pick(elegido); }
            } else if (panel.hidden) {
                // Lista cerrada: el resto de teclas no son del combo.
            } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                activo = siguienteActivo(activo, e.key, shown.length);
                render();
                _scrollActive(panel);
            } else if (e.key === "Escape") {
                e.preventDefault();
                input.value = alAbrir;
                close();
            }
        });
        // Solo valores de la lista: lo demás vuelve al valor de antes.
        // Solo valores de la lista: lo demás vuelve al valor de antes. Sin la
        // lista aún no se decide a ciegas (O6): se decide al llegar.
        function volverSiNoVale() {
            if (input.value !== alAbrir && !partidaValida(input.value, partidas.items)) {
                input.value = alAbrir;
                input.dispatchEvent(new Event("input", { bubbles: true }));
            }
        }
        input.addEventListener("blur", function () {
            if (cargadas) { volverSiNoVale(); }
            close();
        });
        document.addEventListener("click", function (e) {
            if (!wrap.contains(e.target)) { close(); }
        });
    }

    function wirePartidaCombos() {
        document.querySelectorAll(
            "tr.concilia-editable .js-partida-combo"
        ).forEach(function (inp) {
            attachPartidaCombo(inp);
        });
    }

    // F-051 (R13): «Almacén (sin partida)» pone la línea en almacén (partida
    // vacía) sin tocar importes; la fila Contrato sigue siendo Contrato.
    async function elegirAlmacen(input) {
        const tr = input.closest("tr.conciliacion-row");
        const vid = (input.dataset.valuationLineId ||
            (tr ? tr.dataset.forValuationLineId : "") || "").trim();
        if (!vid) { return; }
        input.disabled = true;
        try {
            const resp = await fetch(
                `/api/documents/${documentId}/lines/${vid}/almacen`,
                { method: "POST" }
            );
            if (!resp.ok) {
                // F-053 R25: con alta en Sigrid bloqueante llega el aviso (409).
                let msg = "No se pudo pasar la línea a almacén.";
                try { const j = await resp.json(); if (j && j.detail) msg = j.detail; } catch (e) {}
                window.alert(msg);
                input.disabled = false;
                return;
            }
            window.location.reload();
        } catch (e) {
            window.alert("Error de red pasando la línea a almacén.");
            input.disabled = false;
        }
    }

    // F-051 (R12, review H2): la partida solo viaja si el revisor la
    // cambió respecto a la que pintó la ficha (la FINAL de la línea).
    // Vaciada a propósito => "" (almacén); sin tocar => null («el campo
    // no viene»): guardar una fila que nadie tocó no la manda a almacén
    // ni le reescribe la partida.
    // F-098 R21: con la lista (``items``), la cambiada viaja como su cod.
    function partidaParaEnviar(inp, items) {
        const v = inp.value.trim();
        if (v === String(inp.defaultValue || "").trim()) { return null; }
        return items ? codigoParaEnviar(v, items) : v;
    }

    // F-065 R27 v5: la casilla de partida en rojo (o ya no) con su aviso; el
    // ``title`` de antes (la descripción de la partida) vuelve al quitarlo.
    function marcarPartida(inp, mal) {
        if (mal && !inp.classList.contains("partida-invalida")) {
            inp.dataset.tituloAntes = inp.title || "";
            inp.title = "Partida no válida: elige una de la lista (vacía = almacén)";
        } else if (!mal && inp.classList.contains("partida-invalida")) {
            inp.title = inp.dataset.tituloAntes;
        }
        inp.classList.toggle("partida-invalida", mal);
        if (mal) { inp.setAttribute("aria-invalid", "true"); } else { inp.removeAttribute("aria-invalid"); }
    }

    // F-065 R27 v5: una partida CAMBIADA que no es de la lista de la obra no
    // se guarda nunca (vacía = almacén vale; si Sigrid no respondió, solo
    // almacén; la que la fila ya tenía no viaja y no se mira). Marca en rojo
    // las de ``filas`` que no valen contra ``items`` y las devuelve. Síncrona
    // (pasada 5, CR4): quien guarda espera la lista, valida y arma el cuerpo en
    // el mismo tick, así lo validado es exactamente lo enviado.
    function partidasMalas(filas, items) {
        const malas = [];
        filas.forEach(function (tr) {
            const inp = tr.querySelector(".js-partida-combo");  // toda fila editable la tiene
            const mal = partidaParaEnviar(inp) !== null && !partidaValida(inp.value, items);
            marcarPartida(inp, mal);
            if (mal) { malas.push(inp); }
        });
        return malas;
    }

    // F-065 R8: ¿el mismo número? Tolerancia de coma flotante, no de dinero
    // (un precio de 4 decimales o una cantidad de 3 cuentan).
    function numerosIguales(a, b) {
        if (a === null || b === null) { return a === b; }
        return Math.abs(a - b) < 1e-9;
    }

    // F-065 R8, R9: cuerpo del PATCH .../conciliacion/campos de una fila:
    // SOLO los campos que el administrativo cambió respecto a lo que pintó la
    // ficha (números comparados como números: «115,0» = «115.0000»). Un
    // campo que no viene no cambia; uno vaciado viaja como null (la partida,
    // como "" = almacén). F-106 R12: el importe viaja (y el precio no) si,
    // de precio, importe, cantidad y dto, lo último tecleado fue el importe
    // (``tr.dataset.ultimoCampo``; sin rastro, si el importe cambió); si no, el
    // precio solo si cambió y nunca el importe. Lo usan las tres vías de
    // ``enviarFila``: «Guardar», «Guardar todas» y el guardado previo de la
    // cabecera.
    function _camposCambiados(tr, items) {
        const CAMPOS = ["codigo_partida", "descripcion", "cantidad", "unidad",
                        "precio_unitario", "importe", "descuento", "codigo_externo"];
        const body = {};
        tr.querySelectorAll(".js-cedit").forEach(function (inp) {
            const field = inp.dataset.field;
            if (CAMPOS.indexOf(field) === -1) return;
            if (inp.dataset.numeric === "1") {
                const valor = parseNumEs(inp.value);
                if (!numerosIguales(valor, parseNumEs(inp.defaultValue))) {
                    body[field] = valor;
                }
            } else if (field === "codigo_partida") {
                const valor = partidaParaEnviar(inp, items);
                if (valor !== null) { body[field] = valor; }
            } else {
                const valor = inp.value.trim();
                if (valor !== String(inp.defaultValue || "").trim()) {
                    body[field] = valor || null;
                }
            }
        });
        const ultimo = (tr.dataset && tr.dataset.ultimoCampo) || null;
        if ("importe" in body && (ultimo === "importe" || ultimo === null)) {
            delete body.precio_unitario;
        } else {
            delete body.importe;
        }
        return body;
    }

    // F-065 R18, F-077 R12: las filas (``tr``) de ``filas`` que tienen id de
    // valoración y algo cambiado (cuerpo de PATCH no vacío), en su orden.
    function filasConCambios(filas) {
        return filas.filter(function (tr) {
            const vid = (tr.dataset.forValuationLineId || "").trim();
            return vid && Object.keys(_camposCambiados(tr)).length > 0;
        });
    }

    // F-065 R29: cuántas filas tienen cambios sin guardar (lo usa la
    // confirmación de «Dividir», que recarga la ficha; F-077 ya no lo usa al
    // guardar la cabecera).
    function contarFilasConCambios(filas) {
        return filasConCambios(filas).length;
    }

    // F-077 R12: el motivo de una respuesta no ok: el ``detail`` del servidor
    // (la lista de un 422 unida con « | ») o, si no, el ``statusText``.
    async function motivoDeRespuesta(resp) {
        let motivo = resp.statusText;
        try {
            const b = await resp.json();
            if (Array.isArray(b.detail)) {
                motivo = b.detail.map(function (e) {
                    const loc = e.loc ? e.loc.join(".") : "";
                    return (loc ? loc + ": " : "") + (e.msg || "");
                }).join(" | ");
            } else if (b.detail) {
                motivo = b.detail;
            }
        } catch (_) {}
        return motivo;
    }

    // F-077 R12: el PATCH de fila (F-065 R8, R13: solo lo cambiado, y guardar
    // = bloquear). Única petición de este tipo en el fichero: la usan el
    // «Guardar» de cada fila, «Guardar todas», el guardado previo de
    // «Guardar» / «Guardar y aprobar» y (F-116 R13) el autoguardado de la
    // fila, este con ``{bloquear: false, red: fetchRed}`` (sin bloquear y por
    // la red de verdad: corre dentro de la Cola). ``null`` si fue bien; si
    // no, el motivo.
    async function enviarFila(vid, cuerpo, opciones) {
        const o = opciones || {};
        const bloquear = o.bloquear !== false;
        const red = o.red || fetch;
        let resp;
        try {
            resp = await red(
                `/api/documents/${documentId}/lines/${vid}/conciliacion/campos` + (bloquear ? "?bloquear=1" : ""),
                {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(cuerpo),
                }
            );
        } catch (_) {
            return "error de red";
        }
        return resp.ok ? null : await motivoDeRespuesta(resp);
    }

    // F-077 R5: una fila recién guardada (y bloqueada en el servidor): lo
    // enviado pasa a ser su valor inicial, sin marca de cambio y en solo
    // lectura, así un reintento no la reenvía (el servidor daría 409).
    function consolidarFila(tr) {
        tr.querySelectorAll(".js-cedit").forEach(function (inp) {
            inp.defaultValue = inp.value;
            inp.classList.remove("cedit-dirty");
            inp.disabled = true;
        });
        const boton = tr.querySelector(".js-cedit-save");
        if (boton) { boton.disabled = true; }
    }

    // F-116 R16: los valores de las celdas de la fila (``field`` ⇒ ``value``).
    function valoresDeFila(tr) {
        const valores = {};
        tr.querySelectorAll(".js-cedit").forEach(function (inp) {
            valores[inp.dataset.field] = inp.value;
        });
        return valores;
    }

    // F-116 R16: una fila autoguardada (SIN bloquear): lo enviado pasa a ser
    // su valor inicial (lo tecleado después sigue con cambios); a diferencia de
    // ``consolidarFila``, nada se desactiva.
    function consolidarSinBloquear(tr, enviado) {
        tr.querySelectorAll(".js-cedit").forEach(function (inp) {
            const field = inp.dataset.field;
            if (field in enviado) { inp.defaultValue = enviado[field]; }
            if (inp.value === inp.defaultValue) { inp.classList.remove("cedit-dirty"); }
        });
        tr.classList.remove("fila-no-guardada");
    }

    // F-116 R16: el número de la fila en la tabla (1, 2…), para los avisos.
    function numeroDeLinea(tr) {
        return [].slice.call(linesBody.querySelectorAll("tr.conciliacion-row")).indexOf(tr) + 1;
    }

    // F-116 R13–R17, R26: autoguardado de una fila al salir de una celda.
    // Entra en la Cola en el mismo tick del ``blur`` (R25); cuando le toca,
    // espera la lista de partidas y valida, lee y arma el cuerpo sin nada
    // entre medias (R14, CR4 de F-065). Partida fuera de la lista ⇒ nada de
    // la fila, en rojo, sin ``alert`` (R15, D5 = a). Bien ⇒ consolidada SIN
    // bloquear y marcada (R16); mal ⇒ en rojo con el motivo (R17), sin
    // reintentar sola (R26).
    function autoguardarFila(tr) {
        const vid = (tr.dataset.forValuationLineId || "").trim();
        if (!vid || !document.getElementById("autoguardado-estado")) { return null; }
        return encolar(async function () {
            const lista = await cargarPartidasObra();
            if (partidasMalas([tr], lista.items).length) { return false; }
            const enviado = valoresDeFila(tr);
            const cuerpo = _camposCambiados(tr, lista.items);
            if (!Object.keys(cuerpo).length) { return null; }
            const motivo = await enviarFila(vid, cuerpo, { bloquear: false, red: fetchRed });
            const n = numeroDeLinea(tr);
            if (motivo !== null) {
                marcarFilaNoGuardada(tr, motivo);
                avisarAutoguardado("No se pudo guardar la línea " + n + ": " + motivo);
                return false;
            }
            consolidarSinBloquear(tr, enviado);
            tr.classList.add("fila-autoguardada");
            tr.title = "Guardada automáticamente, sin bloquear";
            tr.dataset.autoguardada = "1";
            avisarAutoguardado("Línea " + n + " guardada");
            document.dispatchEvent(new Event("autoguardado"));
            return true;
        });
    }

    // F-116 R13: al salir de CADA celda editable. Enganchado después de
    // ``wirePartidaCombos`` (su ``blur`` devuelve antes la partida no válida)
    // y de ``wireConciliaEdit``. Sin ``#autoguardado-estado``, nada (R12).
    function wireAutoguardadoFilas() {
        if (!document.getElementById("autoguardado-estado")) { return; }
        linesBody.querySelectorAll("tr.concilia-editable").forEach(function (tr) {
            tr.querySelectorAll(".js-cedit").forEach(function (inp) {
                inp.addEventListener("blur", function () { autoguardarFila(tr); });
            });
        });
    }

    // F-116 R22 (D2 = a): lo que mandan con ``?bloquear=1`` «Guardar todas»,
    // «Guardar» y «Guardar y aprobar»: las de ``conCambios`` (las de
    // ``filasConCambios``) y las autoguardadas en esta carga, en el orden de
    // la tabla. Las bloqueadas no son ``tr.concilia-editable``.
    function filasParaGuardar(filas, conCambios) {
        return filas.filter(function (tr) {
            const vid = (tr.dataset.forValuationLineId || "").trim();
            return conCambios.indexOf(tr) !== -1 || (vid && tr.dataset.autoguardada === "1");
        });
    }

    // F-065 R29: aviso de la confirmación de «Dividir» (recarga la ficha y se
    // perderían). Desde F-077 ya no se da al guardar la cabecera (R13): esos
    // botones guardan antes las filas.
    function avisoFilasSinGuardar(n) {
        if (!n) { return null; }
        return n === 1
            ? "Hay 1 línea con cambios sin guardar"
            : "Hay " + n + " líneas con cambios sin guardar";
    }

    // F-065 R22: revalorar (o cambiar de contrato) descarta lo hecho a mano.
    function avisoRevalorar(n) {
        if (!n) { return null; }
        // F-106 R30: revalorar ya no descarta lo editado a mano, lo conserva.
        return n === 1
            ? "Revalorar conserva 1 línea puesta a mano. ¿Continuar?"
            : "Revalorar conserva " + n + " líneas puestas a mano. ¿Continuar?";
    }

    // F-075 R10: sin contrato solo se valora si el albarán trae importes
    // (valoración directa). Devuelve el aviso, o null si se puede valorar.
    function motivoNoValorar(codigo, traeImportes) {
        if (codigo || traeImportes) { return null; }
        return "Selecciona un contrato antes de valorar.";
    }

    // F-075 R10: «Valorar ahora» se activa con contrato o, sin él, si el
    // albarán trae importes (valoración directa).
    function puedeValorar(codigo, traeImportes) {
        return Boolean(codigo) || Boolean(traeImportes);
    }

    // F-075 R10: qué se dice al quitar el contrato.
    function avisoSinContrato(traeImportes) {
        return traeImportes
            ? "Contrato eliminado. Sin contrato se valora con los importes del albar\u00e1n: pulsa \u00abValorar ahora\u00bb."
            : "Contrato eliminado. Este albar\u00e1n queda sin contrato (no se valora).";
    }

    function confirmarRevalorar() {
        const aviso = avisoRevalorar(DOC_DATA.n_filas_manuales);
        return !aviso || window.confirm(aviso);
    }

    // F-065 R12: el importe que guardará el backend, Q × precio × (1 − dto).
    function importeDeFila(cant, pu, dto) {
        if (cant === null || pu === null) { return null; }
        return Math.round(cant * pu * (1 - (dto || 0) / 100) * 100) / 100;
    }

    // F-106 R11: el precio que despeja el backend (``unitario_despejado`` de
    // comun), importe / (Q × (1 − dto)) a 6 decimales; null sin divisor.
    function precioDespejado(imp, cant, dto) {
        if (imp === null || cant === null) { return null; }
        const divisor = cant * (1 - (dto || 0) / 100);
        if (divisor === 0) { return null; }
        return Math.round((imp / divisor) * 1e6) / 1e6;
    }

    // F-106 R15, F-110 R15: lo que mandará sv9 (``linea_a_sigrid`` de comun):
    // la cantidad a Sigrid es Q × |factor| (el del servidor: cantidad a Sigrid /
    // Q) con el signo del importe. Sin ``conDto`` (la guarda, ``data-alta-dto``)
    // o sin descuento aplicable, el precio es |I| / |cantidad| a 6 decimales
    // (neto). Con ella y 0 < d ≤ 100: ``dto`` = d a 2 decimales y el precio, P a
    // 6 si da el importe al céntimo; si no, el bruto despejado. null si la fila
    // no es a registrar (importe vacío o 0), no hay cantidad o no se despeja.
    function precioASigrid(cant, imp, factor, pu, dto, conDto) {
        if (cant === null || imp === null || imp === 0 || factor === null || isNaN(factor)) { return null; }
        const q = Math.abs(cant * factor);
        if (q <= 1e-9) { return null; }
        const cantidad = imp < 0 ? -q : q;
        const absImp = Math.abs(imp);
        const d = (conDto && typeof dto === "number" && dto > 0 && dto <= 100)
            ? Math.round(dto * 100) / 100 : null;
        if (!conDto) {
            return { cantidad: cantidad, precio: Math.round((absImp / q) * 1e6) / 1e6 };
        }
        if (d === null || d <= 0) {
            return { cantidad: cantidad, precio: Math.round((absImp / q) * 1e6) / 1e6, dto: null };
        }
        if (typeof pu === "number" && isFinite(pu)) {
            const p6 = Math.round(pu * 1e6) / 1e6;
            const calculado = importeDeFila(q, p6, d);
            if (Math.round(Math.abs(calculado - absImp) * 100) / 100 < 0.01) {
                return { cantidad: cantidad, precio: p6, dto: d };
            }
        }
        const despejado = precioDespejado(absImp, q, d);
        return despejado === null ? null : { cantidad: cantidad, precio: despejado, dto: d };
    }

    // F-110 R15: ¿el dto a Sigrid no es el d de la fila? Un d no aplicable
    // (vacío, ≤ 0 o > 100) cuenta como «sin descuento».
    function dtoDifiere(dtoSigrid, d) {
        const ficha = (typeof d === "number" && d > 0 && d <= 100) ? d : null;
        const sigrid = (dtoSigrid === null || dtoSigrid === undefined) ? null : dtoSigrid;
        if (sigrid === null || ficha === null) { return (sigrid === null) !== (ficha === null); }
        return Math.abs(sigrid - ficha) > 1e-6;
    }

    // F-106 R15: el precio como lo pinta la plantilla (``precio_es``): hasta 6
    // decimales, sin ceros finales y al menos 2, en formato español.
    function precioEs(v) {
        const partes = (Math.round(v * 1e6) / 1e6).toFixed(6).split(".");
        let dec = partes[1].replace(/0+$/, "");
        while (dec.length < 2) { dec += "0"; }
        const signo = partes[0].charAt(0) === "-" ? "-" : "";
        const entero = partes[0].replace("-", "").replace(/\B(?=(\d{3})+(?!\d))/g, ".");
        return signo + entero + "," + dec;
    }

    // F-106 R14, R15: una cantidad sin ceros de más («48», «2,5»).
    function cantidadEs(v) {
        return String(Math.round(v * 1e6) / 1e6).replace(".", ",");
    }

    // F-106 R13: un importe a 2 decimales en formato español («1.234,50»).
    function importeEs(v) {
        const partes = (Math.round(v * 100) / 100).toFixed(2).split(".");
        const signo = partes[0].charAt(0) === "-" ? "-" : "";
        const entero = partes[0].replace("-", "").replace(/\B(?=(\d{3})+(?!\d))/g, ".");
        return signo + entero + "," + partes[1];
    }

    // F-106 R15: «A Sigrid: 48 × 2,17 €»; con dto (F-110), «… € −7 %».
    function textoASigrid(a) {
        const dto = (a.dto === null || a.dto === undefined) ? "" : " \u2212" + cantidadEs(a.dto) + " %";
        return "A Sigrid: " + cantidadEs(a.cantidad) + " × " + precioEs(a.precio) + " €" + dto;
    }

    // F-106 R13: «≠ albarán: 104,16» si el importe ya no es el del albarán
    // (``importes.difieren``: 0,01 € o más); null si es el mismo o falta alguno.
    function avisoImporte(imp, albaran) {
        if (imp === null || albaran === null || isNaN(albaran)) { return null; }
        if (Math.round(Math.abs(imp - albaran) * 100) / 100 < 0.01) { return null; }
        return "\u2260 albar\u00e1n: " + importeEs(albaran);
    }

    // F-106 R11: el importe que no deja despejar el precio, en rojo y con el
    // texto del 422 de R7 (``MENSAJE_NO_DESPEJABLE`` de comun).
    function marcarNoDespejable(inp, mal) {
        if (!inp) { return; }
        inp.classList.toggle("importe-no-despejable", mal);
        if (mal) {
            inp.title = "No se puede calcular el precio con cantidad 0 o descuento del 100 %: cambia la cantidad, el descuento o el precio";
            inp.setAttribute("aria-invalid", "true");
        } else {
            inp.title = "";
            inp.removeAttribute("aria-invalid");
        }
    }

    // F-106 R14: el cuerpo de «Recalcular importe» / «Recalcular precio».
    function cuerpoCuadrar(modo) {
        return { cuadrar: modo };
    }

    // F-106 R14: los botones de una fila que no cuadra mandan ``cuadrar`` por
    // la única petición de fila (``enviarFila``: guardar = bloquear) y recargan.
    // Desactivados en la plantilla si la fila está bloqueada o el albarán
    // aprobado.
    function wireCuadrar() {
        linesBody.querySelectorAll(".js-cuadrar").forEach(function (btn) {
            btn.addEventListener("click", async function () {
                const tr = btn.closest("tr");
                const vid = tr ? (tr.dataset.forValuationLineId || "").trim() : "";
                if (!vid || btn.disabled) { return; }
                btn.disabled = true;
                const motivo = await enviarFila(vid, cuerpoCuadrar(btn.dataset.cuadrar));
                if (motivo === null) {
                    window.location.reload();
                    return;
                }
                window.alert("Error al recalcular la línea: " + motivo);
                btn.disabled = false;
            });
        });
    }

    // F-106 R30: «Volver a lo calculado» de una fila editada a mano (con su
    // «Deshacer»): la fila vuelve a lo que calculó la valoración.
    function wireVolverACalculado() {
        linesBody.querySelectorAll(".js-volver-calculado").forEach(function (btn) {
            btn.addEventListener("click", async function () {
                const vid = (btn.dataset.valuationLineId || "").trim();
                if (!vid || btn.disabled) { return; }
                btn.disabled = true;
                try {
                    const resp = await fetch(
                        `/api/documents/${documentId}/lines/${vid}/volver-a-calculado`,
                        { method: "POST" }
                    );
                    if (resp.ok) {
                        window.location.reload();
                        return;
                    }
                    let msg = "No se pudo volver a lo calculado.";
                    try {
                        const j = await resp.json();
                        if (j && j.detail) msg = j.detail;
                    } catch (e) { /* sin cuerpo JSON */ }
                    window.alert(msg);
                } catch (e) {
                    window.alert("Error de red volviendo a lo calculado.");
                }
                btn.disabled = false;
            });
        });
    }

    // F-065 R23: las líneas a traer con su cantidad (obligatoria, ≠ 0), o
    // null si falta alguna (entonces «Incorporar» no se habilita).
    function lineasATraer(seleccion) {
        if (!seleccion.length) { return null; }
        const lineas = [];
        for (let i = 0; i < seleccion.length; i++) {
            const cantidad = parseNumEs(seleccion[i].valor);
            if (cantidad === null || cantidad === 0) { return null; }
            lineas.push({ contrato_line_id: seleccion[i].id, cantidad: cantidad });
        }
        return lineas;
    }

    function wireConciliaEdit() {
        // F-065 R12, F-106 R11, R13, R15: repinta la fila al teclear ``campo``
        // (dentro de wireConciliaEdit, su único llamador).
        // Cantidad, precio o dto ⇒ importe = Q × P × (1 − dto). Importe ⇒ P
        // despejado a 6 decimales y el dto se queda; sin divisor e importe ≠ 0, no
        // se repinta y el importe se marca en rojo. Después, «≠ albarán» y «A
        // Sigrid» con lo que quede en la fila.
        function syncImporteUnitario(tr, campo) {
            const cantEl = tr.querySelector('[data-field="cantidad"]');
            const puEl = tr.querySelector('[data-field="precio_unitario"]');
            const dtoEl = tr.querySelector('[data-field="descuento"]');
            const impEl = tr.querySelector('[data-field="importe"]');
            const cant = cantEl ? parseNumEs(cantEl.value) : null;
            const dto = dtoEl ? parseNumEs(dtoEl.value) : null;
            if (campo === "importe") {
                if (!puEl || !impEl) { return; }
                const imp = parseNumEs(impEl.value);
                const pu = precioDespejado(imp, cant, dto);
                marcarNoDespejable(impEl, pu === null && imp !== null && imp !== 0);
                if (pu !== null) { puEl.value = String(pu); }
            } else if (campo === "cantidad" || campo === "precio_unitario" || campo === "descuento") {
                if (!impEl) { return; }
                const importe = importeDeFila(cant, puEl ? parseNumEs(puEl.value) : null, dto);
                impEl.value = importe === null ? "" : String(importe);
                marcarNoDespejable(impEl, false);
            }
            const imp = impEl ? parseNumEs(impEl.value) : null;
            const aviso = tr.querySelector(".js-aviso-importe");
            if (aviso && impEl && impEl.dataset.importeAlbaran !== undefined) {
                const texto = avisoImporte(imp, parseFloat(impEl.dataset.importeAlbaran));
                aviso.textContent = texto || "";
                aviso.hidden = !texto;
            }
            const sigrid = tr.querySelector(".js-a-sigrid");
            if (puEl && puEl.dataset.factorAlta !== undefined) {
                // F-110 R15, R16: con la guarda, la misma regla de comun (bruto y dto).
                const conDto = puEl.dataset.altaDto === "1";
                const pu = parseNumEs(puEl.value);
                const a = precioASigrid(cant, imp, parseFloat(puEl.dataset.factorAlta), pu, dto, conDto);
                const texto = a ? textoASigrid(a) : null;
                const lineas = String(puEl.title || "").split("\n").filter(function (l) {
                    return l && l.indexOf("A Sigrid:") !== 0;
                });
                if (texto) { lineas.push(texto); }
                puEl.title = lineas.join("\n");
                if (sigrid) {
                    if (texto) { sigrid.textContent = texto; }
                    sigrid.hidden = !a || (pu !== null && Math.abs(a.precio - pu) <= 1e-6
                        && !(conDto && dtoDifiere(a.dto, dto)));
                }
            }
        }

        linesBody.querySelectorAll("tr.concilia-editable").forEach(function (tr) {
            const inputs = tr.querySelectorAll(".js-cedit");
            const saveBtn = tr.querySelector(".js-cedit-save");
            if (!inputs.length || !saveBtn) return;

            inputs.forEach(function (inp) {
                inp.addEventListener("input", function () {
                    inp.classList.toggle("cedit-dirty", inp.value !== inp.defaultValue);
                    // F-106 R12: la última de precio, importe, cantidad y dto
                    // que se tecleó decide si viaja el importe o el precio.
                    if (["precio_unitario", "importe", "cantidad", "descuento"].indexOf(inp.dataset.field) !== -1) {
                        tr.dataset.ultimoCampo = inp.dataset.field;
                    }
                    // El botón "Guardar" de la fila está SIEMPRE visible; aquí
                    // se repinta la fila (importe <-> precio, avisos).
                    syncImporteUnitario(tr, inp.dataset.field);
                });
                // Enter guarda directamente.
                inp.addEventListener("keydown", function (e) {
                    if (e.key === "Enter") { e.preventDefault(); saveBtn.click(); }
                });
            });

            saveBtn.addEventListener("click", async function () {
                const vid = (tr.dataset.forValuationLineId || "").trim();
                if (!vid) return;

                // F-065 R8, R13: solo lo cambiado; «Guardar» bloquea la fila
                // (también sin cambios). R25: si cambian partida, unidad o
                // precio de una fila Contrato, pasa a Nueva SIN confirmación.
                // CR4: desactivado YA (un segundo clic durante la espera no
                // manda otro PATCH); tras la espera, validar y armar el cuerpo
                // sin nada entre medias: lo validado es lo enviado. R27 v5:
                // con una partida fuera de la lista, nada (en rojo).
                saveBtn.disabled = true;
                // F-116 R21, R23: antes, los autoguardados en curso (el ``blur``
                // de la celda ya encoló el suyo, R25); luego, lo pendiente.
                await encolar(function () { return null; });
                const lista = await cargarPartidasObra();
                if (partidasMalas([tr], lista.items).length) {
                    saveBtn.disabled = false;
                    return;
                }
                const body = _camposCambiados(tr, lista.items);
                const original = saveBtn.textContent;
                saveBtn.textContent = "Guardando…";
                const motivo = await enviarFila(vid, body);
                if (motivo === null) {
                    window.location.reload();
                    return;
                }
                window.alert("Error al guardar la línea: " + motivo);
                saveBtn.disabled = false;
                saveBtn.textContent = original;
            });
        });
    }
    // F-065 R27: el combo de partida primero, para que con su panel abierto
    // Enter elija la partida y no dispare el «Guardar» de la fila. R28: el
    // concepto es texto (reapuntar es solo «Origen ✎»).
    wirePartidaCombos();
    wireConciliaEdit();
    wireAutoguardadoFilas();
    wireCuadrar();
    wireVolverACalculado();

    // ------------------------------------------------------------------ //
    // «Dividir» (F-065 R29 v3): el botón de la fila o F7 abren una ventana con
    // el número de líneas (2–20) y la cantidad y la partida de cada una
    // (combo de partidas de la obra; vacía = almacén) con lo que falta por
    // repartir. «Aceptar» solo se habilita si las partes suman la Q de la
    // fila (± 0,005), ninguna es 0 ni de otro signo. Sustituye al F7 de
    // antes (duplicar), que creaba una «Nueva» sin vínculo; F6 no hace nada
    // en la ficha (queda para el navegador).
    // ------------------------------------------------------------------ //
    // Lo que falta por repartir: Q − la suma de ``valores`` (los vacíos no
    // cuentan). Es la cantidad de la última parte (R29 v3), así que se
    // redondea a 1e-6 (solo quita el ruido de la coma flotante), no a
    // milésimas.
    function faltaPorRepartir(q, valores) {
        let suma = 0;
        valores.forEach(function (v) {
            const n = parseNumEs(v);
            if (n !== null) { suma += n; }
        });
        return Math.round((q - suma) * 1e6) / 1e6;
    }

    // Estado de la ventana con la última parte automática (R29 v3): su
    // cantidad (``resto`` = Q − las demás), si va en rojo (0 o de otro signo
    // que Q) y el mensaje. «Aceptar» lo sigue decidiendo ``repartoValido``.
    function estadoReparto(q, demas) {
        const resto = faltaPorRepartir(q, demas);
        const ultimaMal = resto * q <= 0;  // 0 o de otro signo que Q
        let mensaje = "Reparto completo.";
        if (ultimaMal) {
            mensaje = resto === 0
                ? "La última parte quedaría a 0."
                : "Sobra: " + String(Math.abs(resto)).replace(".", ",");
        } else {
            for (let i = 0; i < demas.length; i++) {
                const n = parseNumEs(demas[i]);
                if (n === null) {
                    mensaje = "Falta la cantidad de la parte " + (i + 1) + ".";
                    break;
                }
                if (n * q <= 0) {  // 0 o de otro signo que Q
                    mensaje = "La parte " + (i + 1) + " no puede ser 0 ni de otro signo.";
                    break;
                }
            }
        }
        return { resto: resto, ultimaMal: ultimaMal, mensaje: mensaje };
    }

    function repartoValido(q, valores) {
        if (q === null || q === 0 || valores.length < 2 || valores.length > 20) {
            return false;
        }
        let suma = 0;
        for (let i = 0; i < valores.length; i++) {
            const n = parseNumEs(valores[i]);
            if (n === null || n === 0 || (n > 0) !== (q > 0)) { return false; }
            suma += n;
        }
        // «0,005 o más» no vale (R30), sin el ruido de la coma flotante.
        return Math.abs(suma - q) < 0.005 - 1e-9;
    }

    function cuerpoDivision(valores, partidas) {
        return {
            partes: valores.map(function (v, i) {
                const partida = String(partidas[i] || "").trim();
                return { cantidad: parseNumEs(v), codigo_partida: partida || null };
            })
        };
    }

    function wireDividir() {
        const dialogo = document.getElementById("dividir-dialog");
        if (!dialogo || !linesBody) { return; }
        const qEl = dialogo.querySelector(".js-dividir-q");
        const nEl = dialogo.querySelector(".js-dividir-n");
        const cuerpo = dialogo.querySelector(".js-dividir-partes");
        const faltaEl = dialogo.querySelector(".js-dividir-falta");
        const errorEl = dialogo.querySelector(".js-dividir-error");
        const aceptar = dialogo.querySelector(".js-dividir-aceptar");
        const cancelar = dialogo.querySelector(".js-dividir-cancelar");
        let actual = null;

        function valoresDe(clase) {
            return [].map.call(cuerpo.querySelectorAll(clase), function (inp) {
                return inp.value;
            });
        }
        function cantidades() { return valoresDe(".js-dividir-cantidad"); }
        function partidas() { return valoresDe(".js-dividir-partida"); }

        // La última parte se rellena sola con lo que falta (R29 v3).
        function refrescar() {
            const inputs = cuerpo.querySelectorAll(".js-dividir-cantidad");
            const ultima = inputs[inputs.length - 1];
            const estado = estadoReparto(actual.q, cantidades().slice(0, -1));
            ultima.value = String(estado.resto).replace(".", ",");
            ultima.classList.toggle("dividir-resto-mal", estado.ultimaMal);
            faltaEl.textContent = estado.mensaje;
            aceptar.disabled = !repartoValido(actual.q, cantidades());
        }

        function pintarPartes() {
            let n = parseInt(nEl.value, 10);
            n = Math.max(2, Math.min(20, isNaN(n) ? 2 : n));
            // Solo las que tecleó el administrativo: el resto de antes no.
            const previas = cantidades().slice(0, -1);
            const previasPartida = partidas();
            cuerpo.innerHTML = "";
            for (let i = 0; i < n; i++) {
                const tr = document.createElement("tr");
                const tdNum = document.createElement("td");
                tdNum.textContent = String(i + 1);
                const tdCant = document.createElement("td");
                const cant = document.createElement("input");
                cant.type = "text";
                cant.inputMode = "decimal";
                cant.className = "cell-input cell-num js-dividir-cantidad";
                cant.value = i < previas.length ? previas[i] : "";
                if (i === n - 1) {
                    cant.readOnly = true;
                    cant.tabIndex = -1;
                    cant.classList.add("dividir-auto");
                    cant.title = "Se rellena sola: la cantidad de la línea menos las demás partes.";
                } else {
                    cant.addEventListener("input", refrescar);
                }
                tdCant.appendChild(cant);
                const tdPartida = document.createElement("td");
                const partida = document.createElement("input");
                partida.type = "text";
                partida.autocomplete = "off";
                partida.placeholder = "Almacén";
                partida.className = "cell-input js-dividir-partida";
                partida.value = i < previasPartida.length ? previasPartida[i] : actual.partida;
                tdPartida.appendChild(partida);
                tr.appendChild(tdNum);
                tr.appendChild(tdCant);
                tr.appendChild(tdPartida);
                cuerpo.appendChild(tr);
                attachPartidaCombo(partida, {
                    alElegirAlmacen: function (inp) { inp.value = ""; }
                });
            }
            refrescar();
        }

        function abrir(boton) {
            const filas = [].slice.call(linesBody.querySelectorAll("tr.concilia-editable"));
            const aviso = avisoFilasSinGuardar(contarFilasConCambios(filas));
            if (aviso && !window.confirm(
                aviso + ": dividir recarga la ficha y se perderán. ¿Continuar?"
            )) { return; }
            actual = {
                vid: boton.dataset.valuationLineId,
                q: parseNumEs(boton.dataset.q),
                partida: boton.dataset.partida || ""
            };
            qEl.textContent = String(actual.q).replace(".", ",");
            nEl.value = "2";
            cuerpo.innerHTML = "";
            errorEl.hidden = true;
            pintarPartes();
            dialogo.showModal();
            const primera = cuerpo.querySelector(".js-dividir-cantidad");
            if (primera) { primera.focus(); }
        }

        async function enviar() {
            // «Aceptar» desactivado = reparto que no vale (``refrescar`` lo
            // pone con ``repartoValido`` en cada tecla) o un envío en curso
            // (O7: dos Enter seguidos ya no mandan dos POST).
            if (!actual || aceptar.disabled) { return; }
            aceptar.disabled = true;
            // R27 v5: cada partida, de la lista, vacía (almacén) o la de la
            // propia fila; si no, en rojo y no se envía.
            const res = await cargarPartidasObra();
            let malas = 0;
            cuerpo.querySelectorAll(".js-dividir-partida").forEach(function (inp) {
                const mal = inp.value.trim() !== actual.partida && !partidaValida(inp.value, res.items);
                marcarPartida(inp, mal);
                if (mal) { malas += 1; }
            });
            if (malas) {
                errorEl.textContent = "Hay partidas no válidas (en rojo): elige una de la lista o déjala vacía (almacén).";
                errorEl.hidden = false;
                aceptar.disabled = false;
                return;
            }
            try {
                const resp = await fetch(
                    `/api/documents/${documentId}/lines/${actual.vid}/dividir`,
                    {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        // F-098 R21: cada parte manda el cod de su partida.
                        body: JSON.stringify(cuerpoDivision(cantidades(), partidas().map(function (v) {
                            return codigoParaEnviar(v, res.items);
                        }))),
                    }
                );
                if (!resp.ok) {
                    // 409 (aprobado, fila guardada, alta) y 422 traen el motivo.
                    let msg = "No se pudo dividir la línea.";
                    try {
                        const j = await resp.json();
                        if (j && typeof j.detail === "string") { msg = j.detail; }
                    } catch (e) {}
                    errorEl.textContent = msg;
                    errorEl.hidden = false;
                    aceptar.disabled = false;
                    return;
                }
                window.location.reload();
            } catch (e) {
                errorEl.textContent = "Error de red dividiendo la línea.";
                errorEl.hidden = false;
                aceptar.disabled = false;
            }
        }

        nEl.addEventListener("input", pintarPartes);
        aceptar.addEventListener("click", enviar);
        cancelar.addEventListener("click", function () { dialogo.close(); });
        // Enter acepta (con el combo de partida abierto, Enter es del combo).
        dialogo.addEventListener("keydown", function (e) {
            if (e.key === "Enter" && e.target !== aceptar && e.target !== cancelar) {
                e.preventDefault();
                enviar();
            }
        });
        linesBody.querySelectorAll(".js-dividir").forEach(function (boton) {
            boton.addEventListener("click", function () { abrir(boton); });
        });
        // F7 en una fila abre su «Dividir».
        document.addEventListener("keydown", function (ev) {
            if (ev.key !== "F7" || dialogo.open) { return; }
            const activo = document.activeElement;
            const tr = activo && activo.closest ? activo.closest("tr.conciliacion-row") : null;
            const boton = tr ? tr.querySelector(".js-dividir") : null;
            if (!boton) { return; }
            ev.preventDefault();
            abrir(boton);
        });
    }
    wireDividir();

    // ------------------------------------------------------------------ //
    // «Guardar todas» (F-065 R18): guarda y BLOQUEA solo las filas con
    // cambios, cada una con solo sus campos cambiados (el mismo PATCH que el
    // «Guardar» de la fila). Sin ninguna, lo dice. Recarga al terminar.
    // ------------------------------------------------------------------ //
    const saveAllLinesBtn = document.getElementById("save-all-lines-btn");
    if (saveAllLinesBtn) {
        saveAllLinesBtn.addEventListener("click", async function () {
            // F-116 R22 (D2 = a): las de cambios pendientes y las
            // autoguardadas en esta carga (estas, con ``{}``: solo bloquear).
            function conCambios() {
                const filas = [].slice.call(linesBody.querySelectorAll("tr.concilia-editable"));
                return filasParaGuardar(filas, filasConCambios(filas));
            }
            // F-116 R23: desactivado ya y, antes de elegir filas, esperar a
            // los autoguardados en curso (si no, se reenviaría lo suyo).
            saveAllLinesBtn.disabled = true;
            await encolar(function () { return null; });
            if (!conCambios().length) {
                window.alert("No hay cambios en las líneas.");
                saveAllLinesBtn.disabled = false;
                return;
            }
            // CR4: tras esperar la lista, filas, validación y cuerpos en el
            // mismo tick (lo validado es lo enviado). R27 v5: con alguna
            // partida fuera de la lista no se guarda NADA.
            const lista = await cargarPartidasObra();
            const filas = conCambios();
            if (partidasMalas(filas, lista.items).length) {
                window.alert("Hay partidas no válidas (en rojo): elige una de la lista o déjala vacía (almacén).");
                saveAllLinesBtn.disabled = false;
                return;
            }
            const envios = filas.map(function (tr) {
                return { vid: tr.dataset.forValuationLineId.trim(), cuerpo: _camposCambiados(tr, lista.items) };
            });
            const original = saveAllLinesBtn.textContent;
            saveAllLinesBtn.textContent = "Guardando…";
            const errores = [];
            for (let i = 0; i < envios.length; i++) {
                const vid = envios[i].vid;
                const motivo = await enviarFila(vid, envios[i].cuerpo);
                if (motivo !== null) {
                    errores.push("Línea " + vid + ": " + motivo);
                }
            }
            if (errores.length) {
                window.alert(
                    "Algunas líneas no se guardaron:\n" + errores.join("\n")
                );
                saveAllLinesBtn.disabled = false;
                saveAllLinesBtn.textContent = original;
                return;
            }
            window.location.reload();
        });
    }

    if (addLineBtn) {
        addLineBtn.addEventListener("click", async function () {
            // Añade una línea de albarán suelta (no toca las blancas de la IA).
            // El backend crea una valuation line "Nueva" en blanco; al
            // recargar aparece como fila salmón editable, con su combo de
            // descripción (para copiar una línea de contrato → Sigrid) y su
            // "Borrar ✕".
            addLineBtn.disabled = true;
            try {
                const resp = await fetch(
                    `/api/documents/${documentId}/lines/standalone`,
                    { method: "POST", headers: { "Accept": "application/json" } }
                );
                if (!resp.ok) {
                    let msg = "No se pudo añadir la línea de albarán.";
                    try {
                        const j = await resp.json();
                        if (j && j.detail) msg = j.detail;
                    } catch (_) {}
                    alert(msg);
                    addLineBtn.disabled = false;
                    return;
                }
                window.location.reload();
            } catch (_) {
                alert("Error de red al añadir la línea de albarán.");
                addLineBtn.disabled = false;
            }
        });
    }

    // --------------------------------------------------------------- //
    // Traer líneas contrato (jul 2026): panel multiselección sobre las
    // líneas del contrato (mismas de #contrato-lines-json que ya usa el
    // combo de conciliación). Al incorporar, el backend crea una salmón
    // YA casada (badge Sigrid) por cada seleccionada, con partida,
    // descripción, unidad y precio del contrato; la cantidad queda en
    // blanco para el revisor. Recarga al terminar.
    // --------------------------------------------------------------- //
    (function wireTraerContrato() {
        const btn = document.getElementById("traer-contrato-btn");
        const panel = document.getElementById("traer-contrato-panel");
        const lista = document.getElementById("traer-contrato-lista");
        const buscar = document.getElementById("traer-contrato-buscar");
        const aplicar = document.getElementById("traer-contrato-aplicar");
        const contador = document.getElementById("traer-contrato-contador");
        if (!btn || !panel || !lista || !aplicar || !documentId) return;

        let contratoLines = [];
        try {
            const raw = document.getElementById("contrato-lines-json");
            contratoLines = raw ? JSON.parse(raw.textContent || "[]") : [];
        } catch (_) { contratoLines = []; }

        const seleccion = new Set();
        // F-065 R23: la cantidad de cada línea elegida (obligatoria, ≠ 0).
        const cantidades = new Map();

        function lineasElegidas() {
            return lineasATraer(Array.from(seleccion).map(function (id) {
                return { id: id, valor: cantidades.get(id) || "" };
            }));
        }

        function pintarContador() {
            const n = seleccion.size;
            contador.textContent = n + " seleccionada" + (n === 1 ? "" : "s") +
                (n && lineasElegidas() === null ? " · falta la cantidad" : "");
            aplicar.disabled = lineasElegidas() === null;
            aplicar.textContent = n ? ("Incorporar (" + n + ")") : "Incorporar";
        }

        function pintarLista() {
            const filtro = _normLine(buscar && buscar.value ? buscar.value : "").trim();
            lista.innerHTML = "";
            if (!contratoLines.length) {
                const p = document.createElement("div");
                p.className = "muted small traer-contrato-vacio";
                // (F-141 R16) Sin contrato del documento con ese código.
                p.textContent =
                    "Este albarán no tiene las líneas de su contrato. Pulsa «Guardar y volver a buscar».";
                lista.appendChild(p);
                return;
            }
            let visibles = 0;
            contratoLines.forEach(function (cl) {
                // F-098 (review 1): también por el código completo, como el combo
                // (R18): «CD.99» encuentra la línea de partida 99.01.64 de CD.
                // (F-141 R15) Y por el nombre de la partida.
                const texto = textoBusquedaLinea(cl);
                if (filtro && texto.indexOf(filtro) === -1) return;
                visibles += 1;
                const fila = document.createElement("label");
                fila.className = "traer-contrato-item";
                const chk = document.createElement("input");
                chk.type = "checkbox";
                chk.checked = seleccion.has(cl.id);
                const cant = document.createElement("input");
                cant.type = "text";
                cant.inputMode = "decimal";
                cant.className = "traer-contrato-cantidad";
                cant.placeholder = "Cantidad";
                cant.title = "Cantidad de esta línea (obligatoria)";
                cant.value = cantidades.get(cl.id) || "";
                cant.hidden = !chk.checked;
                cant.addEventListener("click", function (ev) { ev.preventDefault(); });
                cant.addEventListener("input", function () {
                    cantidades.set(cl.id, cant.value);
                    pintarContador();
                });
                chk.addEventListener("change", function () {
                    if (chk.checked) seleccion.add(cl.id);
                    else seleccion.delete(cl.id);
                    cant.hidden = !chk.checked;
                    if (chk.checked) cant.focus();
                    pintarContador();
                });
                const span = document.createElement("span");
                span.textContent = cl.label || (cl.part + " · " + cl.desc);
                fila.appendChild(chk);
                fila.appendChild(span);
                fila.appendChild(cant);
                lista.appendChild(fila);
            });
            if (!visibles) {
                const p = document.createElement("div");
                p.className = "muted small traer-contrato-vacio";
                p.textContent = "Sin coincidencias con el filtro.";
                lista.appendChild(p);
            }
        }

        btn.addEventListener("click", function (ev) {
            ev.stopPropagation();
            const abierto = !panel.hidden;
            panel.hidden = abierto;
            if (!abierto) {
                pintarLista();
                pintarContador();
                if (buscar) { buscar.value = ""; buscar.focus(); }
            }
        });
        if (buscar) buscar.addEventListener("input", pintarLista);
        panel.addEventListener("click", function (ev) { ev.stopPropagation(); });
        document.addEventListener("click", function () { panel.hidden = true; });
        document.addEventListener("keydown", function (ev) {
            if (ev.key === "Escape") panel.hidden = true;
        });

        aplicar.addEventListener("click", async function () {
            const lineas = lineasElegidas();
            if (lineas === null) return;
            aplicar.disabled = true;
            try {
                const resp = await fetch(
                    `/api/documents/${documentId}/lines/from-contrato`,
                    {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                        },
                        body: JSON.stringify({ lineas: lineas }),
                    }
                );
                if (!resp.ok) {
                    let msg = "No se pudieron incorporar las líneas.";
                    try {
                        const j = await resp.json();
                        if (j && j.detail) msg = j.detail;
                    } catch (_) {}
                    alert(msg);
                    aplicar.disabled = false;
                    return;
                }
                window.location.reload();
            } catch (_) {
                alert("Error de red al incorporar las líneas del contrato.");
                aplicar.disabled = false;
            }
        });
    })();

    // --------------------------------------------------------------- //
    // Edicion de lineas (#4/#5/#6): unidad y unitario editables,
    // recalculo importe<->unitario, dirty-tracking y deshacer.
    //
    //   - cantidad o unitario cambian -> importe = cantidad * unitario.
    //   - importe cambia            -> unitario = importe / cantidad.
    //   - Toda edicion marca la fila "dirty". Solo las filas dirty con
    //     valuation_line_id envian valuation_line_update al guardar (asi
    //     no se corrompen conversiones de lineas no tocadas).
    //   - "Deshacer" restaura los valores tal cual se cargo la pagina y
    //     elimina las filas nuevas no guardadas.
    // --------------------------------------------------------------- //
    function _rowField(row, field) {
        return row.querySelector('[data-field="' + field + '"]');
    }
    function _num(el) {
        if (!el) return null;
        const v = (el.value || "").trim();
        if (!v) return null;
        const n = Number(v);
        return Number.isFinite(n) ? n : null;
    }
    function _round2(n) { return Math.round(n * 100) / 100; }
    function _markDirty(row) {
        if (!row || (row.classList && row.classList.contains("conciliacion-row"))) return;
        row.dataset.dirty = "1";
        if (undoBtn) undoBtn.hidden = false;
    }

    // Recalculo + dirty al teclear (no es una "accion" de undo todavia;
    // la accion se registra al CONFIRMAR el campo, evento change).
    linesBody.addEventListener("input", function (evt) {
        const el = evt.target;
        if (!el || !el.dataset || !el.dataset.field) return;
        const row = el.closest("tr");
        if (!row || (row.classList && row.classList.contains("conciliacion-row"))) return;
        _markDirty(row);

        const field = el.dataset.field;
        const cantEl = _rowField(row, "cantidad");
        const puEl = _rowField(row, "precio_unitario");
        const impEl = _rowField(row, "importe");

        if (field === "cantidad" || field === "precio_unitario") {
            const c = _num(cantEl), pu = _num(puEl);
            if (impEl && c !== null && pu !== null) impEl.value = String(_round2(c * pu));
        } else if (field === "importe") {
            const c = _num(cantEl), imp = _num(impEl);
            if (puEl && c !== null && c !== 0 && imp !== null) puEl.value = String(_round2(imp / c));
        }
    });

    // --------------------------------------------------------------- //
    // PILA DE DESHACER (#6): deshace la ULTIMA accion, con suelo en lo
    // ultimo guardado. Cada guardado navega a redirect_url (recarga), asi
    // que la pila arranca vacia en cada carga = ultimo guardado. Una
    // "accion" es: confirmar la edicion de un campo (change), añadir linea
    // o eliminar linea. Capturamos el estado serializando el <tbody>; las
    // escuchas estan DELEGADAS en linesBody, asi que reemplazar innerHTML
    // no las pierde.
    // --------------------------------------------------------------- //
    function _syncDomForSnapshot() {
        linesBody.querySelectorAll("input").forEach(function (el) {
            if (el.type === "checkbox" || el.type === "radio") {
                if (el.checked) el.setAttribute("checked", "checked");
                else el.removeAttribute("checked");
            } else {
                el.setAttribute("value", el.value);
            }
        });
        linesBody.querySelectorAll("textarea").forEach(function (el) {
            el.textContent = el.value;
        });
        linesBody.querySelectorAll("select").forEach(function (sel) {
            Array.prototype.forEach.call(sel.options, function (opt) {
                if (opt.selected) opt.setAttribute("selected", "selected");
                else opt.removeAttribute("selected");
            });
        });
    }
    function _captureState() {
        _syncDomForSnapshot();
        return linesBody.innerHTML;
    }
    let _undoStack = [];
    let _lastState = _captureState();   // baseline = ultimo guardado
    function _refreshUndoBtn() {
        if (undoBtn) undoBtn.hidden = (_undoStack.length === 0);
    }
    // Registra una accion: empuja el estado PREVIO y fija el actual.
    function pushUndoAction() {
        _undoStack.push(_lastState);
        _lastState = _captureState();
        _refreshUndoBtn();
    }
    function _doUndo() {
        if (_undoStack.length === 0) return;
        const prev = _undoStack.pop();
        linesBody.innerHTML = prev;     // listeners delegados -> sobreviven
        _lastState = prev;
        reindexRows();
        _refreshUndoBtn();
    }

    // Confirmar la edicion de un campo (blur/Enter) = una accion.
    linesBody.addEventListener("change", function (evt) {
        const el = evt.target;
        if (!el || !el.dataset || !el.dataset.field) return;
        const row = el.closest("tr");
        if (!row || (row.classList && row.classList.contains("conciliacion-row"))) return;
        pushUndoAction();
    });

    if (undoBtn) {
        undoBtn.addEventListener("click", _doUndo);
    }

    // --------------------------------------------------------------- //
    // Desplegables de cabecera: al elegir un proveedor o una obra de la
    // lista (proveedores/obras con contrato en el proyecto) rellenamos los
    // inputs existentes (que son los que se guardan por id). "Escribir
    // manualmente" (value vacio) no toca nada.
    // --------------------------------------------------------------- //
    // --------------------------------------------------------------- //
    // Comboboxes de cabecera (elegir proveedor / obra) CON BUSQUEDA.
    // Sustituyen a los <select>: un input donde escribes y filtra por
    // SUBCADENA (sin distinguir mayusculas ni acentos) sobre la lista
    // que se trae de Sigrid bajo demanda (al enfocar). Al elegir, rellena
    // los inputs reales (proveedor_cif/nombre, obra_codigo/nombre) que son
    // los que se guardan. La caja de busqueda no se guarda.
    // --------------------------------------------------------------- //
    function _norm(s) {
        return (s || "").toString().toLowerCase()
            .normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    }
    function _comboLabel(kind, val, nombre) {
        if (kind === "obra") {
            return (val || "s/codigo") + (nombre ? " — " + nombre : "");
        }
        return (nombre || "Sin nombre") + (val ? " — " + val : "");
    }
    // Puntuacion de coincidencia texto extraido (IA) vs nombre de Sigrid.
    // 1.0 si uno contiene al otro; si no, fraccion de tokens (>=3 letras)
    // del texto que aparecen en el candidato. Ambos normalizados.
    function _matchScore(qNorm, candNorm) {
        if (!qNorm || !candNorm) return 0;
        if (candNorm.indexOf(qNorm) !== -1 || qNorm.indexOf(candNorm) !== -1) {
            return 1;
        }
        const toks = qNorm.split(/\s+/).filter(function (t) {
            return t.length >= 3;
        });
        if (!toks.length) return 0;
        let hits = 0;
        toks.forEach(function (t) { if (candNorm.indexOf(t) !== -1) hits++; });
        return hits / toks.length;
    }

    // F-114: combo de proveedor con «Solo de la obra» desmarcado = búsqueda
    // en el servidor entre TODOS los proveedores vivos de Sigrid. Funciones
    // puras y autocontenidas (los tests las sacan una a una con node).
    // R3: el texto recortado, o null si no llega al mínimo (3, como
    // MINIMO_BUSQUEDA_PROVEEDOR de sv4); entonces no se llama.
    function textoBusquedaProveedor(valor) {
        const t = (valor == null ? "" : String(valor)).trim();
        return t.length >= 3 ? t : null;
    }
    function urlProveedoresTodos(endpoint, texto) {
        return endpoint + "?q=" + encodeURIComponent(texto);
    }
    // R6: un CIF con varias fichas vivas en Sigrid lo dice en la etiqueta.
    function etiquetaProveedorGlobal(it) {
        const base = _comboLabel("proveedor", it.cif, it.nombre);
        return it.fichas > 1 ? base + " · " + it.fichas + " fichas en Sigrid" : base;
    }
    // R10: lista de la obra vacía (o sin obra) ⇒ invitar a desmarcar.
    function mensajeListaObraVacia(error) {
        const motivo = (error || "Sin proveedores con contrato en la obra")
            .replace(/\.\s*$/, "");
        return motivo + ". Desmarca «Solo de la obra» para buscar entre todos los proveedores de Sigrid";
    }

    // F-115 R14, R15, R19: cambiar el proveedor (o la obra) quita el contrato
    // y vuelve a buscar y a valorar; antes del auto-guardado se pide
    // confirmación. Funciones puras (los tests las sacan una a una con node).
    // CIF comparable como ``normalizar_cif`` de comun: mayúsculas, solo
    // [A-Z0-9] y sin el prefijo ES de país (11 caracteres).
    function _normCif(v) {
        let t = String(v == null ? "" : v).toUpperCase().replace(/[^0-9A-Z]/g, "");
        if (t.length === 11 && t.indexOf("ES") === 0) { t = t.slice(2); }
        return t;
    }
    // Obra comparable como ``canonizar_codigo_obra``: 3 dígitos ⇒ 0 delante.
    function _normObra(v) {
        const t = String(v == null ? "" : v).trim().toUpperCase();
        return /^[0-9]{3}$/.test(t) ? "0" + t : t;
    }
    // El texto de la confirmación, o null si no hay que preguntar: mismo
    // valor normalizado, o el albarán no tiene contrato ni valoración.
    function avisoCambioCabecera(kind, previo, nuevo, doc) {
        const norm = kind === "obra" ? _normObra : _normCif;
        if (norm(previo) === norm(nuevo)) { return null; }
        const d = doc || {};
        const codigo = d.selected_contrato_codigo || "";
        if (!codigo && !d.valuation) { return null; }
        const n = Number(d.n_filas_manuales) || 0;
        const manuales = n > 0 ? (n === 1 ? " y 1 puesta a mano" : " y " + n + " puestas a mano") : "";
        const quita = codigo ? " quita el contrato " + codigo + " y" : "";
        const busca = kind === "obra"
            ? " vuelve a buscar los contratos del mismo proveedor en la nueva obra y a valorar."
            : " vuelve a buscar contratos y a valorar.";
        const sujeto = kind === "obra" ? "Cambiar la obra" : "Cambiar el proveedor";
        return sujeto + quita + busca + " Las líneas leídas se conservan" + manuales +
            ". ¿Continuar?";
    }

    function initCombo(combo) {
        const input = combo.querySelector(".combo-input");
        const panel = combo.querySelector(".combo-panel");
        if (!input || !panel) return;
        const kind = combo.dataset.kind;
        const endpoint = combo.dataset.endpoint;
        const valInputId = combo.dataset.valInput;
        const nombreInputId = combo.dataset.nombreInput;
        const obraInputId = combo.dataset.obraInput || "";

        let items = [];        // [{val, nombre, label, norm}]
        let filtered = [];
        let loadedKey = null;  // clave (obra) para la que se cargo
        let loading = false;
        let activeIdx = -1;

        // F-114: solo el combo de proveedor con su check «Solo de la obra».
        // Marcado (siempre al cargar, R9; no se recuerda) = el combo de hoy;
        // desmarcado = búsqueda en el servidor entre todos los de Sigrid.
        const soloObraCheck = (kind === "proveedor" && combo.dataset.soloObraCheck)
            ? document.getElementById(combo.dataset.soloObraCheck) : null;
        const endpointTodos = combo.dataset.endpointTodos || "";
        const cabecera = soloObraCheck && combo.closest(".campo-combo");
        const rotulo = cabecera ? cabecera.querySelector(".campo-combo-cabecera span") : null;
        const ROTULO_OBRA = rotulo ? rotulo.textContent : "";
        const ROTULO_TODOS = "Elegir proveedor (todos los de Sigrid) — escribe al menos 3 letras del nombre o del CIF";
        let secuencia = 0;       // R4: solo pinta la respuesta de la última petición
        let temporizador = null; // R4: debounce de 300 ms
        let masGlobal = false;   // R5
        function soloObra() { return !soloObraCheck || soloObraCheck.checked; }

        function currentObra() {
            if (!obraInputId) return "";
            const el = document.getElementById(obraInputId);
            return el ? (el.value || "").trim() : "";
        }
        function close() { panel.hidden = true; activeIdx = -1; }
        function msg(text, cls) {
            panel.innerHTML = "";
            const d = document.createElement("div");
            d.className = "combo-msg" + (cls ? " " + cls : "");
            d.textContent = text;
            panel.appendChild(d);
            panel.hidden = false;
        }
        function render(list) {
            filtered = list;
            if (loading) { msg("Cargando de Sigrid…"); return; }
            // F-114 R10: la obra no tiene proveedores ⇒ invitar a desmarcar.
            if (!list.length && soloObraCheck && soloObra() && !items.length) {
                msg(mensajeListaObraVacia(null)); return;
            }
            if (!list.length) { msg("Sin coincidencias"); return; }
            panel.innerHTML = "";
            list.forEach(function (it, i) {
                const d = document.createElement("div");
                d.className = "combo-item" + (i === activeIdx ? " active" : "");
                d.textContent = it.label;
                // F-114 R6 (D2): sv4 solo guarda el CIF; con varias fichas
                // vivas, sigrid-api no sabrá cuál es en un alta sin contrato.
                if (it.fichas > 1) {
                    d.title = "Este CIF tiene " + it.fichas + " fichas en Sigrid: el alta " +
                        "sin contrato puede salir «proveedor ambiguo»";
                }
                // mousedown (no click) para que dispare antes del blur del input
                d.addEventListener("mousedown", function (e) {
                    e.preventDefault();
                    choose(it);
                });
                panel.appendChild(d);
            });
            // F-114 R5: la línea final no es elegible (no está en «filtered»).
            if (!soloObra() && masGlobal) {
                const m = document.createElement("div");
                m.className = "combo-msg";
                m.textContent = "Hay más proveedores: escribe más para afinar";
                panel.appendChild(m);
            }
            panel.hidden = false;
        }
        function applyFilter() {
            activeIdx = -1;
            // F-114 R3: lo que devuelve la búsqueda global no se vuelve a filtrar.
            if (!soloObra()) { render(items); return; }
            const q = _norm(input.value);
            if (!q) { render(items); return; }
            render(items.filter(function (it) { return it.norm.indexOf(q) !== -1; }));
        }
        function choose(it) {
            const vEl = document.getElementById(valInputId);
            const nEl = document.getElementById(nombreInputId);
            // F-115 R14, R15: confirmar antes de tocar nada; al cancelar, el
            // combo vuelve al valor anterior y no se guarda.
            const aviso = avisoCambioCabecera(kind, vEl ? vEl.value : "", it.val, DOC_DATA);
            if (aviso && !window.confirm(aviso)) {
                input.value = combo.dataset.label || "";
                close();
                return;
            }
            if (vEl) vEl.value = it.val || "";
            if (nEl) nEl.value = it.nombre || "";
            // FIX (jun 2026): al cambiar de OBRA, la dirección que hay en
            // pantalla pertenece a la obra anterior. La vaciamos aquí; el
            // sv3 escribirá la dirección canónica de Sigrid en el
            // siguiente "Volver a buscar" / selección de contrato (el
            // refetch ahora refresca obra_nombre + obra_direccion).
            if (kind === "obra") {
                const dEl = document.getElementById("obra_direccion");
                if (dEl) dEl.value = "";
            }
            input.value = it.label;
            combo.dataset.label = it.label;
            close();
            // Auto-guardado: al elegir obra/proveedor de Sigrid, persistir
            // de inmediato (PUT) sin pulsar «Guardar». sendSave navega a la
            // URL de retorno (recarga el detalle ya guardado).
            if (typeof sendSave === "function") { sendSave(false); }
        }
        async function ensureLoaded(silent) {
            const key = obraInputId ? (currentObra() || "_") : "_";
            if (loading) return;
            if (loadedKey === key && items.length) return;
            loading = true; loadedKey = key;
            const n = secuencia;
            if (!silent) msg("Cargando de Sigrid…");
            let url = endpoint;
            if (obraInputId) url += "?obra=" + encodeURIComponent(currentObra());
            try {
                const resp = await fetch(url, { headers: { "Accept": "application/json" } });
                const data = await resp.json();
                loading = false;
                // F-114 R8: el check cambió mientras llegaba: no se pinta.
                if (n !== secuencia) { items = []; loadedKey = null; return; }
                if (!data || !data.ok) {
                    items = []; loadedKey = null;
                    const error = (data && data.error) || "Sigrid no disponible";
                    // F-114 R10: sin código de obra ⇒ invitar a desmarcar.
                    if (!silent && soloObraCheck && /Falta el codigo de obra/.test(error)) {
                        msg(mensajeListaObraVacia(error));
                    } else if (!silent) {
                        msg("⚠ " + error, "combo-error");
                    }
                    return;
                }
                items = (data.items || []).map(function (it) {
                    const val = (kind === "obra") ? (it.codigo || "") : (it.cif || "");
                    const nombre = it.nombre || "";
                    const label = _comboLabel(kind, val, nombre);
                    return { val: val, nombre: nombre, label: label, norm: _norm(label) };
                });
                if (!silent) applyFilter();
            } catch (e) {
                loading = false; items = []; loadedKey = null;
                if (n !== secuencia) return;
                if (!silent) msg("⚠ Error de red consultando Sigrid", "combo-error");
            }
        }

        // F-114 R3, R4: búsqueda global con debounce; menos de 3 caracteres
        // (o la etiqueta del proveedor actual, que es lo que hay al enfocar)
        // ⇒ aviso sin llamar. Cada llamada invalida las anteriores.
        function buscarGlobal() {
            clearTimeout(temporizador);
            const n = ++secuencia;
            const texto = input.value === combo.dataset.label
                ? null : textoBusquedaProveedor(input.value);
            if (texto === null) {
                items = []; filtered = []; masGlobal = false;
                msg("Escribe al menos 3 letras del nombre o del CIF");
                return;
            }
            temporizador = setTimeout(function () { pedirGlobal(texto, n); }, 300);
        }
        async function pedirGlobal(texto, n) {
            if (n !== secuencia) return;
            msg("Buscando en Sigrid…");
            let data = null;
            try {
                const resp = await fetch(urlProveedoresTodos(endpointTodos, texto),
                    { headers: { "Accept": "application/json" } });
                data = await resp.json();
            } catch (e) {
                if (n !== secuencia) return;
                items = []; filtered = []; masGlobal = false;
                msg("⚠ Error de red consultando Sigrid", "combo-error");   // R11
                return;
            }
            if (n !== secuencia) return;   // R4: respuesta vieja
            if (!data || !data.ok) {       // R11
                items = []; filtered = []; masGlobal = false;
                msg("⚠ " + ((data && data.error) || "Sigrid no disponible"), "combo-error");
                return;
            }
            items = (data.items || []).map(function (it) {
                const label = etiquetaProveedorGlobal(it);
                return { val: it.cif || "", nombre: it.nombre || "", label: label,
                         norm: _norm(label), fichas: it.fichas || 0 };
            });
            masGlobal = !!data.mas;
            activeIdx = -1;
            render(items);
        }
        // F-114 R8: cambiar el check vacía, cierra y deja la etiqueta actual;
        // no guarda nada ni lo recuerda en el navegador (R9).
        if (soloObraCheck) {
            soloObraCheck.addEventListener("change", function () {
                clearTimeout(temporizador);
                ++secuencia;
                items = []; filtered = []; loadedKey = null; masGlobal = false;
                close();
                if (rotulo) rotulo.textContent = soloObra() ? ROTULO_OBRA : ROTULO_TODOS;
                if (combo.dataset.label != null) input.value = combo.dataset.label;
            });
        }

        input.addEventListener("focus", function () {
            input.select();
            if (!soloObra()) { buscarGlobal(); return; }
            ensureLoaded();
        });
        input.addEventListener("input", function () {
            if (combo.dataset.suggested) {
                combo.classList.remove("combo-suggested");
                delete combo.dataset.suggested;
                input.removeAttribute("title");
            }
            if (!soloObra()) { buscarGlobal(); return; }
            if (items.length || loading) applyFilter();
            else ensureLoaded();
        });
        input.addEventListener("keydown", function (e) {
            if (e.key === "ArrowDown") {
                if (panel.hidden) { applyFilter(); return; }
                activeIdx = Math.min(activeIdx + 1, filtered.length - 1);
                render(filtered); e.preventDefault();
            } else if (e.key === "ArrowUp") {
                activeIdx = Math.max(activeIdx - 1, 0);
                render(filtered); e.preventDefault();
            } else if (e.key === "Enter") {
                if (activeIdx >= 0 && filtered[activeIdx]) {
                    choose(filtered[activeIdx]); e.preventDefault();
                }
            } else if (e.key === "Escape") {
                close();
            }
        });
        input.addEventListener("blur", function () {
            // F-114: al salir de la caja, la búsqueda global pendiente o en
            // vuelo ya no reabre el panel.
            if (!soloObra()) { clearTimeout(temporizador); ++secuencia; }
            // retardo para permitir el mousedown de un item
            setTimeout(function () {
                close();
                if (combo.dataset.label != null) input.value = combo.dataset.label;
            }, 150);
        });

        // Propuesta por coincidencia de texto: cuando la IA no localizo
        // bien el codigo de obra / CIF, usamos el nombre extraido para
        // proponer la mejor coincidencia de Sigrid (misma lista que el
        // desplegable), dejandola pre-seleccionada y marcada "sugerido".
        combo._proposeBest = async function (text) {
            const vEl2 = document.getElementById(valInputId);
            if (vEl2 && (vEl2.value || "").trim()) return false;  // no pisar
            const q = _norm(text || "");
            if (!q) return false;
            await ensureLoaded(true);   // carga silenciosa (sin abrir panel)
            if (!items.length) return false;
            let best = null, bestScore = 0;
            items.forEach(function (it) {
                const s = _matchScore(q, _norm(it.nombre || ""));
                if (s > bestScore) { bestScore = s; best = it; }
            });
            if (best && bestScore >= 0.5) {
                choose(best);
                combo.classList.add("combo-suggested");
                combo.dataset.suggested = "1";
                input.title = "Sugerido por coincidencia de texto — verificalo";
                return true;
            }
            return false;
        };
    }

    // Excluimos los combos de lineas de contrato (.combo-lines): son
    // LOCALES (filtran CONTRATO_LINES en memoria) y NO deben pasar por
    // initCombo, que hace fetch a Sigrid y mostraba "Sigrid no disponible".
    document.querySelectorAll(".combo:not(.combo-lines)").forEach(initCombo);

    // Al cargar: si la IA no fijo el codigo de obra / CIF del proveedor,
    // proponer por coincidencia de texto. El proveedor depende de la obra
    // (sus contratos), asi que se resuelve primero la obra.
    (async function proposeHeaderMatches() {
        const obraCombo = document.querySelector('.combo[data-kind="obra"]');
        const provCombo = document.querySelector('.combo[data-kind="proveedor"]');
        const obraCodigo = document.getElementById("obra_codigo");
        const obraNombre = document.getElementById("obra_nombre");
        const provCif = document.getElementById("proveedor_cif");
        const provNombre = document.getElementById("proveedor_nombre");

        if (obraCombo && obraCombo._proposeBest &&
            obraCodigo && !(obraCodigo.value || "").trim() &&
            obraNombre && (obraNombre.value || "").trim()) {
            try { await obraCombo._proposeBest(obraNombre.value); } catch (_) {}
        }
        if (provCombo && provCombo._proposeBest &&
            obraCodigo && (obraCodigo.value || "").trim() &&
            provCif && !(provCif.value || "").trim() &&
            provNombre && (provNombre.value || "").trim()) {
            try { await provCombo._proposeBest(provNombre.value); } catch (_) {}
        }
    })();

    function readNumericOrNull(input) {
        if (!input) return null;
        const value = (input.value || "").trim();
        if (!value) return null;
        const n = Number(value);
        return Number.isFinite(n) ? n : null;
    }

    function readTextOrNull(input) {
        if (!input) return null;
        const value = (input.value || "").trim();
        return value || null;
    }

    // --------------------------------------------------------------- //
    // F-108 · la fecha del albarán: se escribe a mano (dd/mm/aaaa y los
    // demás formatos admitidos) o se elige en el calendario; se guarda
    // AAAA-MM-DD. Misma regla que domain/services/fecha_albaran.py (R20).
    // --------------------------------------------------------------- //

    // R3: el aviso de una fecha no admitida (el mismo texto que el servidor).
    function avisoFechaNoValida(texto) {
        return "Fecha del albarán no válida: «" + texto + "». Escríbela como dd/mm/aaaa "
            + "(p. ej. 28/10/2026) o elígela en el calendario.";
    }

    // R1–R3, R20: "AAAA-MM-DD" si se admite, "" si está vacía y null si no
    // se admite (formato o día que no existe). Día antes que mes; año de 2
    // cifras ⇒ 20aa. Sin Date (año 0–99 y zona horaria).
    function parseFechaEs(texto) {
        const limpio = String(texto === null || texto === undefined ? "" : texto).trim();
        if (!limpio) { return ""; }
        let ano, mes, dia;
        let r = /^(\d{4})-(\d{2})-(\d{2})$/.exec(limpio);
        if (r) {
            ano = Number(r[1]); mes = Number(r[2]); dia = Number(r[3]);
        } else {
            r = /^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{2}|\d{4})$/.exec(limpio);
            if (!r) { return null; }
            dia = Number(r[1]); mes = Number(r[2]); ano = Number(r[3]);
            if (r[3].length === 2) { ano += 2000; }
        }
        if (ano < 1 || mes < 1 || mes > 12 || dia < 1) { return null; }
        const bisiesto = (ano % 4 === 0 && ano % 100 !== 0) || ano % 400 === 0;
        const dias = [31, bisiesto ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mes - 1];
        if (dia > dias) { return null; }
        return String(ano).padStart(4, "0") + "-" + String(mes).padStart(2, "0") + "-"
            + String(dia).padStart(2, "0");
    }

    // R4: "AAAA-MM-DD" ⇒ "dd/mm/aaaa".
    function fechaParaVer(iso) {
        const p = String(iso || "").split("-");
        return p.length === 3 ? p[2] + "/" + p[1] + "/" + p[0] : String(iso || "");
    }

    // R19: lo que viaja en el PUT: ISO si se admite, null si está vacía y lo
    // escrito (recortado) si no se admite: el servidor responde el 422 (R7).
    function fechaParaEnviar() {
        const campo = document.getElementById("fecha");
        if (!campo) { return null; }
        const iso = parseFechaEs(campo.value);
        if (iso === null) { return (campo.value || "").trim(); }
        return iso || null;
    }

    // R17: en rojo, con el aviso debajo; lo escrito no se toca.
    function marcarFechaNoValida(texto) {
        const campo = document.getElementById("fecha");
        const error = document.getElementById("fecha-error");
        if (campo) {
            campo.classList.add("campo-no-valido");
            campo.setAttribute("aria-invalid", "true");
        }
        if (error) {
            error.textContent = avisoFechaNoValida(texto);
            error.hidden = false;
        }
    }

    function limpiarMarcaFecha() {
        const campo = document.getElementById("fecha");
        const error = document.getElementById("fecha-error");
        if (campo) {
            campo.classList.remove("campo-no-valido");
            campo.removeAttribute("aria-invalid");
        }
        if (error) {
            error.textContent = "";
            error.hidden = true;
        }
    }

    // R18: la guarda de «Guardar» y «Guardar y aprobar»: con una fecha no
    // admitida, marca, avisa, deja el foco en el campo y dice que no.
    function fechaEscritaValida() {
        const campo = document.getElementById("fecha");
        if (!campo || campo.readOnly) { return true; }
        if (parseFechaEs(campo.value) !== null) { return true; }
        const texto = (campo.value || "").trim();
        marcarFechaNoValida(texto);
        window.alert(avisoFechaNoValida(texto));
        campo.focus();
        return false;
    }

    // R14–R17, R21: al salir del campo, dd/mm/aaaa o la marca; al teclear,
    // se quita la marca; el botón abre el selector nativo en el día escrito
    // (sin showPicker, o si falla, lo deja visible y con el foco) y elegir un
    // día lo escribe. Ninguno toca el teclado (sin preventDefault). Sin el
    // botón o el selector (ficha aprobada) no hace nada.
    function wireFechaAlbaran() {
        const campo = document.getElementById("fecha");
        const cal = document.getElementById("fecha_calendario");
        const boton = document.querySelector(".js-fecha-calendario");
        if (!campo || !cal || !boton) { return; }
        campo.addEventListener("blur", function () {
            const iso = parseFechaEs(campo.value);
            if (iso === null) {
                marcarFechaNoValida((campo.value || "").trim());
                return;
            }
            limpiarMarcaFecha();
            campo.value = iso ? fechaParaVer(iso) : "";
        });
        campo.addEventListener("input", limpiarMarcaFecha);
        boton.addEventListener("click", function () {
            cal.value = parseFechaEs(campo.value) || "";
            try {
                if (typeof cal.showPicker !== "function") { throw new Error("sin showPicker"); }
                cal.showPicker();
            } catch (_) {
                cal.classList.add("visible");
                cal.focus();
            }
        });
        cal.addEventListener("change", function () {
            if (!cal.value) { return; }
            campo.value = fechaParaVer(cal.value);
            limpiarMarcaFecha();
            cal.classList.remove("visible");
        });
    }

    wireFechaAlbaran();

    // --------------------------------------------------------------- //
    // F-116 R7–R12, R26 · autoguardado de la cabecera: al salir de fecha,
    // número, forma de pago o notas con un valor admitido distinto de lo
    // guardado, se encola el PATCH de ese campo solo, sin recargar. Fallos
    // sin ``alert`` (D8 = a): marca en el campo y ``#autoguardado-estado``.
    // --------------------------------------------------------------- //
    function avisarAutoguardado(texto) {
        const estado = document.getElementById("autoguardado-estado");
        if (estado) { estado.textContent = texto; }
    }

    // La etiqueta del campo para los avisos (la de la ficha).
    function etiquetaCampoCabecera(id) {
        return ({
            fecha: "Fecha",
            numero_albaran: "Número albarán",
            forma_pago: "Forma de pago",
            review_notes: "Notas de revisión",
        })[id] || id;
    }

    // R7: lo que viajaría: la fecha en ``AAAA-MM-DD`` (no admitida ⇒ ``ok``
    // falso; vacía ⇒ null) y los textos recortados (vacío ⇒ null).
    function valorCabeceraParaGuardar(campo) {
        if (campo.id === "fecha") {
            const iso = parseFechaEs(campo.value);
            if (iso === null) { return { ok: false, valor: null }; }
            return { ok: true, valor: iso || null };
        }
        const texto = String(campo.value || "").trim();
        return { ok: true, valor: texto || null };
    }

    // Lo guardado (``data-guardado``), normalizado como lo que viajaría (una
    // fecha vieja ``dd/mm/aaaa`` cuenta como su ISO).
    function valorGuardadoCabecera(campo) {
        const guardado = String(campo.dataset.guardado || "").trim();
        if (campo.id === "fecha") { return parseFechaEs(guardado) || guardado || null; }
        return guardado || null;
    }

    // R7, R10, R11, R26. Se compara con lo último ENCOLADO si lo hay (si no,
    // con lo guardado): cambiar y volver a lo de antes con el primero aún en
    // la Cola también viaja. Un fallo no se reintenta solo: el siguiente
    // ``blur`` con cambios (o los botones) lo hace.
    function autoguardarCampoCabecera(campo) {
        if (!campo || !document.getElementById("autoguardado-estado")) { return null; }
        const v = valorCabeceraParaGuardar(campo);
        if (!v.ok) { return null; }  // R9: la marca de F-108 ya la puso su ``blur``
        const referencia = campo._enCola !== undefined ? campo._enCola : valorGuardadoCabecera(campo);
        if (v.valor === referencia) { return null; }
        const cuerpo = {};
        cuerpo[campo.id] = v.valor;
        const turno = {};
        campo._enCola = v.valor;
        campo._turnoCola = turno;
        const etiqueta = etiquetaCampoCabecera(campo.id);
        return encolar(async function () {
            let motivo = null;
            let guardado = v.valor;
            try {
                const resp = await fetchRed(`/api/documents/${documentId}/cabecera`, {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(cuerpo),
                });
                if (!resp.ok) {
                    motivo = await motivoDeRespuesta(resp);
                } else {
                    try {
                        const b = await resp.json();
                        if (b && b.cabecera && campo.id in b.cabecera) { guardado = b.cabecera[campo.id]; }
                    } catch (_) {}
                }
            } catch (_) {
                motivo = "error de red";
            }
            if (campo._turnoCola === turno) { campo._enCola = undefined; }
            if (motivo !== null) {
                campo.classList.remove("campo-guardado");
                campo.classList.add("campo-no-guardado");
                campo.title = motivo;
                avisarAutoguardado("No se pudo guardar " + etiqueta.toLowerCase() + ": " + motivo);
                return false;
            }
            campo.dataset.guardado = guardado === null ? "" : guardado;
            campo.classList.remove("campo-no-guardado");
            campo.classList.add("campo-guardado");
            campo.title = "Guardado automáticamente";
            avisarAutoguardado(etiqueta + " guardado");
            document.dispatchEvent(new Event("autoguardado"));
            return true;
        });
    }

    // R7, R8, R12: ``blur`` de los cuatro campos y ``change`` del calendario,
    // enganchados DESPUÉS de ``wireFechaAlbaran`` (su ``blur`` ya reescribió o
    // marcó la fecha). Al volver a teclear se quita la marca de guardado.
    function wireAutoguardadoCabecera() {
        if (!document.getElementById("autoguardado-estado")) { return; }
        ["fecha", "numero_albaran", "forma_pago", "review_notes"].forEach(function (id) {
            const campo = document.getElementById(id);
            if (!campo) { return; }
            campo.addEventListener("blur", function () { autoguardarCampoCabecera(campo); });
            campo.addEventListener("input", function () { campo.classList.remove("campo-guardado"); });
        });
        const cal = document.getElementById("fecha_calendario");
        const fecha = document.getElementById("fecha");
        if (cal && fecha) {
            cal.addEventListener("change", function () { autoguardarCampoCabecera(fecha); });
        }
    }

    wireAutoguardadoCabecera();

    function collectSelectedContratoCodigo() {
        const el = document.getElementById("selected_contrato_codigo");
        if (!el) return null;
        const raw = (el.value || "").trim();
        return raw || null;
    }

    function collectPayload(markApproved) {
        const getInput = function (id) {
            const el = document.getElementById(id);
            if (!el) return null;
            const value = (el.value || "").trim();
            return value || null;
        };
        // F-065 R1: guardar la cabecera solo guarda la cabecera: ni las
        // blancas ni las filas viajan (las filas tienen su PATCH).
        return {
            proveedor_nombre: getInput("proveedor_nombre"),
            proveedor_cif: getInput("proveedor_cif"),
            // F-108 R19: ISO, null o lo escrito (el servidor dice el 422).
            fecha: fechaParaEnviar(),
            numero_albaran: getInput("numero_albaran"),
            forma_pago: getInput("forma_pago"),
            obra_codigo: getInput("obra_codigo"),
            obra_nombre: getInput("obra_nombre"),
            obra_direccion: getInput("obra_direccion"),
            review_notes: getInput("review_notes"),
            approved_by: getInput("approved_by"),
            approved: Boolean(markApproved),
            selected_contrato_codigo: collectSelectedContratoCodigo(),
        };
    }

    async function sendSave(markApproved) {
        const payload = collectPayload(markApproved);
        // F-052 D4-A: «Guardar» (no «Aprobar») pide al backend que relance
        // la búsqueda de contratos si el CIF o la obra ya no son los del
        // último rastro. El backend decide si cambiaron.
        const query = markApproved ? "" : "?buscar_si_cambia=1";
        const response = await fetch(`/api/documents/${documentId}${query}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        if (!response.ok) {
            let detail = response.statusText;
            try {
                const body = await response.json();
                detail = body.detail || detail;
            } catch (_) {}
            alert("Error al guardar: " + detail);
            return false;
        }
        const body = await response.json();
        window.location.href = body.redirect_url;
        return true;
    }

    // F-077 R4: la fila cuyo PATCH falló, en rojo con su motivo en el title.
    function marcarFilaNoGuardada(tr, motivo) {
        tr.classList.add("fila-no-guardada");
        tr.title = motivo;
    }

    function limpiarFilasNoGuardadas() {
        linesBody.querySelectorAll("tr.fila-no-guardada").forEach(function (tr) {
            tr.classList.remove("fila-no-guardada");
            tr.title = "";
        });
    }

    // F-077 R1, R3–R5: guarda, una a una y en el orden de la tabla, las filas
    // con cambios (el mismo PATCH que el «Guardar» de cada fila). Primero espera
    // la lista de partidas y, en el mismo tick, elige las filas, las valida
    // (F-065 R27 v5) y arma los cuerpos: lo validado es lo enviado (CR4). Al
    // primer fallo para; cada fila guardada se consolida. Devuelve
    // ``{malas, guardadas, motivo}``.
    //
    // F-116 R22, R23: primero espera a que la Cola se vacíe (los autoguardados
    // en curso; si no, se reenviaría lo que van a mandar) y manda, además de
    // las filas con cambios, las autoguardadas sin bloquear (con lo pendiente,
    // ``{}`` si nada). Una que se bloquea deja de contar como autoguardada.
    async function guardarFilasPendientes() {
        await encolar(function () { return null; });
        const lista = await cargarPartidasObra();
        const todas = [].slice.call(linesBody.querySelectorAll("tr.concilia-editable"));
        const filas = filasParaGuardar(todas, filasConCambios(todas));
        if (partidasMalas(filas, lista.items).length) {
            return { malas: true, guardadas: 0, motivo: null };
        }
        const envios = filas.map(function (tr) {
            return { tr: tr, vid: tr.dataset.forValuationLineId.trim(), cuerpo: _camposCambiados(tr, lista.items) };
        });
        let guardadas = 0;
        for (let i = 0; i < envios.length; i++) {
            const motivo = await enviarFila(envios[i].vid, envios[i].cuerpo);
            if (motivo !== null) {
                marcarFilaNoGuardada(envios[i].tr, motivo);
                return { malas: false, guardadas: guardadas, motivo: motivo };
            }
            consolidarFila(envios[i].tr);
            delete envios[i].tr.dataset.autoguardada;
            guardadas += 1;
        }
        return { malas: false, guardadas: guardadas, motivo: null };
    }

    // F-077 R6, R8 y F-143 R10: los avisos de aprobar tras guardar filas (el
    // pintado al cargar ya no vale): ``{suma, sinSigrid}`` con ``aviso_suma`` y
    // ``aviso_sin_sigrid`` del documento ("" si no hay), o null si la lectura
    // falla.
    async function avisosAprobarVigentes() {
        try {
            const resp = await fetch(`/api/documents/${documentId}`, {
                headers: { "Accept": "application/json" },
            });
            if (!resp.ok) { return null; }
            const doc = await resp.json();
            return {
                suma: (doc && doc.aviso_suma) || "",
                sinSigrid: (doc && doc.aviso_sin_sigrid) || "",
            };
        } catch (_) {
            return null;
        }
    }

    // F-143 R10: una sola confirmación con los dos avisos: el de la suma (que
    // ya trae «¿Aprobar igualmente?») y, detrás, el de las filas que no irán a
    // Sigrid; la pregunta, una vez y al final. "" si no hay ninguno.
    function avisoAprobar(avisos) {
        const pregunta = " ¿Aprobar igualmente?";
        if (!avisos.sinSigrid) { return avisos.suma || ""; }
        let suma = avisos.suma || "";
        if (suma.endsWith(pregunta)) { suma = suma.slice(0, -pregunta.length); }
        return (suma ? suma + "\n\n" : "") + avisos.sinSigrid + pregunta;
    }

    // F-077 R1–R10 (sustituye a F-065 R19; R21 se mantiene): «Guardar» y
    // «Guardar y aprobar» guardan antes las filas con cambios y solo si todas
    // van bien guardan (o aprueban) la cabecera. No es atómico: si algo falla
    // después, las filas guardadas quedan guardadas. Mientras dura, los dos
    // botones desactivados y un segundo clic no hace nada (R10); al parar sin
    // navegar vuelven a como estaban (el de aprobar puede venir desactivado de
    // la plantilla si no está valorado).
    async function guardarCabecera(markApproved) {
        if (guardarCabecera.enMarcha) { return; }
        // F-108 R18: con una fecha no admitida no se envía nada (ni filas ni
        // cabecera): aviso y foco en el campo.
        if (!fechaEscritaValida()) { return; }
        guardarCabecera.enMarcha = true;
        const botones = [saveBtn, approveBtn].filter(Boolean);
        const antes = botones.map(function (b) { return b.disabled; });
        botones.forEach(function (b) { b.disabled = true; });
        function reactivar() {
            botones.forEach(function (b, i) { b.disabled = antes[i]; });
            guardarCabecera.enMarcha = false;
        }

        limpiarFilasNoGuardadas();
        const r = await guardarFilasPendientes();
        if (r.malas) {
            window.alert("Hay partidas no válidas (en rojo): elige una de la lista o déjala vacía (almacén).");
            reactivar();
            return;
        }
        if (r.motivo !== null) {
            window.alert("No se pudo guardar una línea (en rojo): " + r.motivo + ". "
                + (markApproved ? "No se ha aprobado el albarán." : "No se ha guardado la cabecera."));
            reactivar();
            return;
        }
        if (markApproved) {
            // R6 (F-065 R21) y F-143 R10: confirmar con el aviso de la suma y
            // el de las filas sin cantidad o importe, los vigentes si se acaba
            // de guardar alguna fila; si no, los pintados.
            const avisos = r.guardadas
                ? await avisosAprobarVigentes()
                : {
                    suma: approveBtn ? approveBtn.dataset.avisoSuma || "" : "",
                    sinSigrid: approveBtn ? approveBtn.dataset.avisoSinSigrid || "" : "",
                };
            if (avisos === null) {
                window.alert("No se pudo comprobar la suma de las líneas: recarga y vuelve a aprobar.");
                window.location.reload();
                return;
            }
            const aviso = avisoAprobar(avisos);
            if (aviso && !window.confirm(aviso)) {
                if (r.guardadas) { window.location.reload(); } else { reactivar(); }
                return;
            }
        }
        let ok = false;
        try {
            ok = await sendSave(markApproved);
        } catch (_) {
            alert("Error al guardar: error de red");
        }
        if (!ok) {
            if (r.guardadas) { window.location.reload(); } else { reactivar(); }
        }
    }

    if (saveBtn) saveBtn.addEventListener("click", function () { guardarCabecera(false); });
    if (approveBtn) approveBtn.addEventListener("click", function () { guardarCabecera(true); });

    // --------------------------------------------------------------- //
    // Botón "Valorar ahora" — dispara la valoración (sv7 → sv6 → sv5)
    // sin necesidad de aprobar ni reabrir el documento.
    //
    // El backend solo permite valorar si hay selected_contrato_codigo,
    // pero por defensa redundante deshabilitamos el botón visualmente
    // (atributo disabled en el HTML cuando no hay contrato).
    //
    // Tras el click:
    //   - Deshabilita el botón durante la petición.
    //   - POST /api/documents/{id}/valuate.
    //   - Muestra un breve mensaje informativo y deja el botón
    //     habilitado de nuevo (el revisor puede reintentar si quiere).
    // --------------------------------------------------------------- //
    function paintValuateStatus(kind, text) {
        if (!valuateStatus) return;
        valuateStatus.hidden = false;
        valuateStatus.className = "valuate-status valuate-" + kind;
        valuateStatus.textContent = text;
    }

    // La valoracion es ASINCRONA (sv7 -> sv6 -> sv5 escriben en
    // albaran_valuations). Tras lanzarla sondeamos el documento hasta
    // que aparezca una valoracion NUEVA (distinto valuation_id o
    // created_at_utc que la que habia al cargar la pagina) y entonces
    // refrescamos. Si tarda demasiado, ofrecemos refresco manual.
    async function pollUntilValued(baselineId, baselineTs) {
        const maxTries = 40;       // ~2 min a 3s
        const intervalMs = 3000;
        for (let i = 0; i < maxTries; i++) {
            await new Promise(function (r) { setTimeout(r, intervalMs); });
            try {
                const resp = await fetch(
                    `/api/documents/${documentId}`,
                    { headers: { "Accept": "application/json" } }
                );
                if (!resp.ok) continue;
                const b = await resp.json();
                const v = b && b.valuation;
                if (v && (String(v.valuation_id || "") !== baselineId
                        || String(v.created_at_utc || "") !== baselineTs)) {
                    paintValuateStatus(
                        "ok", "Valoracion completada. Actualizando…"
                    );
                    window.location.reload();
                    return;
                }
            } catch (_) { /* reintenta en el siguiente ciclo */ }
        }
        paintValuateStatus(
            "ok", "La valoracion esta tardando mas de lo normal."
        );
        if (valuateStatus) {
            const a = document.createElement("a");
            a.href = "#";
            a.textContent = " Refrescar ahora";
            a.addEventListener("click", function (e) {
                e.preventDefault(); window.location.reload();
            });
            valuateStatus.appendChild(a);
        }
    }

    async function triggerValuate() {
        if (!valuateBtn) return;

        // El backend valora contra el contrato GUARDADO en BBDD. Para que
        // el revisor no tenga que pulsar "Guardar" aparte tras seleccionar
        // el contrato, este botón hace dos pasos:
        //   1) Guarda la selección actual (PUT, SIN redirigir).
        //   2) Dispara la valoración (POST /valuate → sv7 → sv6 → sv5).
        const codigo = collectSelectedContratoCodigo();
        const motivo = motivoNoValorar(codigo, valuateBtn.dataset.traeImportes === "1");
        if (motivo) {
            paintValuateStatus("error", motivo);
            return;
        }

        valuateBtn.disabled = true;
        const _valuateTxt = valuateBtn.textContent;
        valuateBtn.textContent = "Valorando…";
        paintValuateStatus(
            "loading",
            "Guardando selección y lanzando valoración…"
        );
        try {
            // Paso 1: persistir la selección (y los campos editados) sin
            // navegar fuera de la página.
            const saveResp = await fetch(`/api/documents/${documentId}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(collectPayload(false)),
            });
            if (!saveResp.ok) {
                let detail = saveResp.statusText;
                try {
                    const b = await saveResp.json();
                    detail = b.detail || detail;
                } catch (_) {}
                paintValuateStatus(
                    "error",
                    "Error al guardar la selección: " + detail
                );
                return;
            }

            // Paso 2: disparar la valoración.
            const response = await fetch(
                `/api/documents/${documentId}/valuate`,
                { method: "POST", headers: { "Content-Type": "application/json" } }
            );
            let body = null;
            try { body = await response.json(); } catch (_) {}
            if (!response.ok) {
                const detail = (body && body.detail) || response.statusText;
                paintValuateStatus("error", "Error: " + detail);
                return;
            }
            // FIX (jun 2026): el backend ahora informa si el orquestador
            // (sv7) ACEPTÓ realmente la valoración. Antes el front decía
            // "Valorando…" y sondeaba 2 minutos aunque sv7 estuviera
            // caído o hubiera respondido no_op (bug: "dice que lanza
            // valorar, pero no lo hace"). Si no se aceptó, avisamos con
            // el motivo y NO sondeamos.
            if (body && body.accepted === false) {
                paintValuateStatus(
                    "error",
                    body.message || "El orquestador no aceptó la valoración."
                );
                return;
            }
            // Lanzada OK: ahora esperamos (sondeo) a que la valoracion
            // asincrona termine y refrescamos sola la pagina.
            const baselineId = (valuateBtn.dataset.currentValId || "");
            const baselineTs = (valuateBtn.dataset.currentValTs || "");
            paintValuateStatus(
                "loading",
                "Valorando… (esto puede tardar unos segundos)"
            );
            await pollUntilValued(baselineId, baselineTs);
        } catch (exc) {
            paintValuateStatus("error", "Error de red: " + (exc && exc.message || exc));
        } finally {
            // Volvemos a habilitar el botón. El revisor puede pulsar
            // otra vez si quiere reintentar (cada click genera un
            // selected_at_utc distinto → sv7 lo trata como una nueva
            // revaluación legítima).
            valuateBtn.disabled = false;
            valuateBtn.textContent = _valuateTxt;
        }
    }

    if (valuateBtn) {
        valuateBtn.addEventListener("click", function (event) {
            event.preventDefault();
            if (!confirmarRevalorar()) return;
            triggerValuate();
        });
    }

    // --------------------------------------------------------------- //
    // Combo de contrato (jun 2026)
    //
    // Un único combo con autocompletar (mismo makeLineCombo que las filas
    // de conciliación) que lista los contratos detectados por CIF+obra MÁS
    // la opción «Sin contrato». Sustituye al <select> del caso "varios" y
    // al estado fijo del caso "1 contrato". Al elegir:
    //   - contrato real → escribe el código en el hidden y reutiliza
    //     triggerValuate() (guarda con PUT y RE-VALORA con sondeo).
    //   - «Sin contrato» → vacía el hidden y solo GUARDA (PUT); no se valora
    //     porque no hay nada contra qué hacerlo (el backend ya persiste NULL
    //     y el botón "Valorar ahora" queda deshabilitado).
    // Cuando el proceso no detectó contrato, el combo arranca en «Sin
    // contrato» (hidden vacío) y solo ofrece esa opción hasta que se
    // re-busque corrigiendo CIF/obra.
    // --------------------------------------------------------------- //
    // --------------------------------------------------------------- //
    // Combo de contrato REMOTO (jun 2026)
    //
    // Igual que los desplegables de obra/proveedor: al desplegarlo consulta
    // Sigrid EN VIVO (GET /api/sigrid/contratos?obra=&cif=) con la obra y el
    // CIF actuales del formulario; al escribir filtra en local. Resuelve el
    // caso de cambiar de obra: ya no depende de lo cacheado en Postgres.
    //
    // Al elegir un contrato real, como valorar exige que las LÍNEAS del
    // contrato estén cacheadas (sv5 las lee de Postgres), el flujo es:
    //   1) fija el código en el hidden + guarda (PUT con la obra/cif),
    //   2) re-fetch en sv3 (consulta Sigrid y CACHEA contratos + líneas),
    //   3) triggerValuate (re-guarda selección + valora + recarga).
    // «Sin contrato» solo guarda (no valora).
    // --------------------------------------------------------------- //
    function initContratoComboRemoto() {
        const mount = document.getElementById("contrato-combo-mount");
        const hidden = document.getElementById("selected_contrato_codigo");
        if (!mount || !hidden) return;

        const headerBtn = findHeaderContratoBtn();
        const cards = document.querySelectorAll(".js-contrato-card");
        const statusEl = document.getElementById("contrato-combo-status");
        const SIN = "__sin_contrato__";
        const SIN_ITEM = { codigo: SIN, label: "\ud83d\udeab Sin contrato", norm: _norm("sin contrato") };

        // Etiquetas de los contratos YA cacheados (solo para el estado inicial).
        const labelByCodigo = {};
        const dataTag = document.getElementById("contratos-combo-data");
        if (dataTag) {
            try {
                (JSON.parse(dataTag.textContent) || []).forEach(function (c) {
                    labelByCodigo[c.codigo] = c.label;
                });
            } catch (_) {}
        }

        function obraActual() {
            const el = document.getElementById("obra_codigo");
            return el ? (el.value || "").trim() : "";
        }
        function cifActual() {
            const el = document.getElementById("proveedor_cif");
            return el ? (el.value || "").trim() : "";
        }
        function syncHeaderBtn(codigo) {
            if (!headerBtn) return;
            // El boton SIEMPRE visible. Si el mapa cliente tiene la URL
            // directa del PDF, la usamos; si no, dejamos el href del
            // template (/documents/<id>/contrato-pdf), que resuelve el PDF
            // en el servidor. Antes se ocultaba el boton cuando el mapa no
            // tenia la URL: ese era el motivo de que no apareciera.
            const url = codigo ? contratosPdfMap[codigo] : null;
            if (url) {
                headerBtn.href = url;
            }
            if (codigo) {
                headerBtn.title = "Abrir el PDF del contrato " + codigo;
            }
            headerBtn.style.display = "";
        }
        function showCard(codigo) {
            cards.forEach(function (card) {
                card.style.display = card.dataset.codigo === codigo ? "" : "none";
            });
        }
        function status(kind, text) {
            if (!statusEl) return;
            statusEl.hidden = false;
            statusEl.className = "valuate-status valuate-" + kind;
            statusEl.textContent = text;
        }

        // ---- DOM del combo (mismas clases .combo que obra/proveedor) ----
        const combo = document.createElement("div");
        combo.className = "combo combo-lines js-contrato-combo";
        const input = document.createElement("input");
        input.type = "text";
        input.className = "combo-input";
        input.setAttribute("autocomplete", "off");
        input.placeholder = "Escribe para buscar el contrato en Sigrid\u2026";
        const panel = document.createElement("div");
        panel.className = "combo-panel";
        panel.hidden = true;
        combo.appendChild(input);
        combo.appendChild(panel);
        mount.appendChild(combo);

        let items = [];        // [{codigo,label,norm}] (contratos de Sigrid)
        let filtered = [];
        let activeIdx = -1;
        let loadedKey = null;
        let loading = false;

        function place() {
            const r = input.getBoundingClientRect();
            panel.style.position = "fixed";
            panel.style.top = (r.bottom + 4) + "px";
            panel.style.left = r.left + "px";
            panel.style.minWidth = Math.max(r.width, 360) + "px";
            panel.style.maxWidth = "720px";
        }
        function close() { panel.hidden = true; activeIdx = -1; }
        function msg(text, cls) {
            panel.innerHTML = "";
            const d = document.createElement("div");
            d.className = "combo-msg" + (cls ? " " + cls : "");
            d.textContent = text;
            panel.appendChild(d);
            panel.hidden = false;
            place();
        }
        function render(list) {
            filtered = list;
            if (!list.length) { msg("Sin coincidencias"); return; }
            panel.innerHTML = "";
            list.forEach(function (it, i) {
                const d = document.createElement("div");
                d.className = "combo-item" + (i === activeIdx ? " active" : "");
                d.textContent = it.label;
                d.addEventListener("mousedown", function (e) {
                    e.preventDefault();
                    onPick(it.codigo);
                });
                panel.appendChild(d);
            });
            panel.hidden = false;
            place();
        }
        function applyFilter() {
            activeIdx = -1;
            const q = _norm(input.value);
            const matches = !q ? items.slice()
                : items.filter(function (it) { return it.norm.indexOf(q) !== -1; });
            // «Sin contrato» siempre disponible, arriba del todo.
            render([SIN_ITEM].concat(matches));
        }
        async function ensureLoaded() {
            const key = obraActual() + "|" + cifActual();
            if (loading) return;
            if (loadedKey === key && items.length) { applyFilter(); return; }
            const obra = obraActual();
            if (!obra) {
                items = []; loadedKey = key;
                msg("Indica primero la obra para buscar sus contratos. Puedes elegir \u00abSin contrato\u00bb.");
                return;
            }
            loading = true; loadedKey = key;
            msg("Cargando de Sigrid\u2026");
            let url = "/api/sigrid/contratos?obra=" + encodeURIComponent(obra);
            const cif = cifActual();
            if (cif) url += "&cif=" + encodeURIComponent(cif);
            try {
                const resp = await fetch(url, { headers: { "Accept": "application/json" } });
                const data = await resp.json();
                loading = false;
                if (!data || !data.ok) {
                    items = []; loadedKey = null;
                    msg("\u26a0 " + ((data && data.error) || "Sigrid no disponible") + " \u2014 puedes elegir \u00abSin contrato\u00bb.", "combo-error");
                    return;
                }
                items = (data.items || []).map(function (it) {
                    const codigo = it.codigo || "";
                    const prov = it.nombre_proveedor || "";
                    const label = codigo
                        + (it.nombre ? " \u2014 " + it.nombre : "")
                        + (prov ? " \u00b7 " + prov : "");
                    return { codigo: codigo, label: label, norm: _norm(label) };
                });
                applyFilter();
            } catch (e) {
                loading = false; items = []; loadedKey = null;
                msg("\u26a0 Error de red consultando Sigrid \u2014 puedes elegir \u00abSin contrato\u00bb.", "combo-error");
            }
        }

        input.addEventListener("focus", function () { input.select(); ensureLoaded(); });
        input.addEventListener("click", function () { ensureLoaded(); });
        input.addEventListener("input", function () {
            if (items.length || loading) applyFilter(); else ensureLoaded();
        });
        input.addEventListener("keydown", function (e) {
            if (e.key === "ArrowDown") {
                if (panel.hidden) { applyFilter(); return; }
                activeIdx = Math.min(activeIdx + 1, filtered.length - 1);
                render(filtered); e.preventDefault();
            } else if (e.key === "ArrowUp") {
                activeIdx = Math.max(activeIdx - 1, 0);
                render(filtered); e.preventDefault();
            } else if (e.key === "Enter") {
                if (activeIdx >= 0 && filtered[activeIdx]) {
                    onPick(filtered[activeIdx].codigo); e.preventDefault();
                }
            } else if (e.key === "Escape") {
                close();
            }
        });
        input.addEventListener("blur", function () { setTimeout(close, 150); });
        document.addEventListener("click", function (e) {
            if (!combo.contains(e.target)) close();
        });
        window.addEventListener("scroll", function () { if (!panel.hidden) close(); }, true);

        // ---- Estado inicial ----
        const current = (hidden.value || "").trim();
        showCard(current);
        syncHeaderBtn(current || null);
        if (valuateBtn) valuateBtn.disabled = !puedeValorar(current, valuateBtn.dataset.traeImportes === "1");
        input.value = current ? (labelByCodigo[current] || current) : "";
        if (!current) input.placeholder = "Sin contrato \u2014 escribe para buscar en Sigrid\u2026";

        async function persistSelection() {
            const resp = await fetch(`/api/documents/${documentId}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(collectPayload(false)),
            });
            if (!resp.ok) {
                let detail = resp.statusText;
                try { const b = await resp.json(); detail = b.detail || detail; } catch (_) {}
                throw new Error(detail);
            }
        }
        async function cacheContratosEnSigrid() {
            // Re-fetch: consulta Sigrid por la cif+obra YA guardadas y cachea
            // contratos + líneas. En solo-front lo hace el fallback LOCAL
            // (síncrono); en producción, sv3 vía cola. Devuelve el outcome
            // {status, count, selected_contrato_codigo, message} o null si
            // la llamada falla.
            try {
                const r = await fetch(
                    `/api/documents/${documentId}/re-fetch-contratos`,
                    { method: "POST", headers: { "Content-Type": "application/json" } }
                );
                if (!r.ok) return null;
                return await r.json();
            } catch (_) { return null; }
        }

        async function onPick(codigo) {
            close();
            const sinContrato = (codigo === SIN || !codigo);
            // F-065 R22: otro contrato = revalorar (descarta lo hecho a mano).
            if (!sinContrato && !confirmarRevalorar()) return;
            const real = sinContrato ? "" : codigo;

            hidden.value = real;
            showCard(real);
            syncHeaderBtn(real || null);
            input.value = sinContrato ? "" : (labelByCodigo[real] || real);
            if (sinContrato) input.placeholder = "Sin contrato \u2014 escribe para buscar en Sigrid\u2026";

            if (sinContrato) {
                const traeImportes = Boolean(valuateBtn && valuateBtn.dataset.traeImportes === "1");
                if (valuateBtn) valuateBtn.disabled = !puedeValorar("", traeImportes);
                status("loading", "Guardando \u00abSin contrato\u00bb\u2026");
                try {
                    await persistSelection();
                    status("ok", avisoSinContrato(traeImportes));
                } catch (exc) {
                    status("error", "Error al guardar: " + (exc && exc.message || exc));
                }
                return;
            }

            if (valuateBtn) valuateBtn.disabled = false;
            status("loading", "Contrato seleccionado. Trayendo de Sigrid y valorando\u2026");
            try {
                await persistSelection();          // 1) guarda obra/cif/selected
                const rf = await cacheContratosEnSigrid();  // 2) cachea contrato+líneas
                // Camino ASÍNCRONO (colas): sv3 recibió el encargo, bajará
                // el PDF/MD del contrato y ENCADENARÁ la valoración él
                // mismo. NO es un error (aunque count venga a 0: aún no ha
                // terminado). Sondeamos hasta que aparezca la valoración.
                if (rf && rf.status === "queued") {
                    status("loading",
                        "Contrato guardado \u2713 Trayendo el contrato de "
                        + "Sigrid y preparando la valoraci\u00f3n\u2026 esta "
                        + "p\u00e1gina se actualizar\u00e1 sola al terminar "
                        + "(no hace falta refrescar).");
                    if (valuateBtn) valuateBtn.disabled = true;
                    const baseId = (valuateBtn && valuateBtn.dataset.currentValId) || "";
                    const baseTs = (valuateBtn && valuateBtn.dataset.currentValTs) || "";
                    pollUntilValued(baseId, baseTs);
                    return;
                }
                // Fallo REAL del re-fetch (Sigrid caído, 0 resultados, o sin
                // cola NI fallback local): avisamos claro y NO valoramos
                // (así evitamos el 409 "sin contrato").
                // OJO: NO usar `rf.count === 0` como señal de error. Con el
                // flujo por colas la respuesta llega ANTES de que sv3
                // procese, así que count viene SIEMPRE a 0 aunque todo vaya
                // bien (el caso "queued" ya hizo return arriba). Solo son
                // fallo real los estados explícitos.
                if (rf && (rf.status === "sigrid_error"
                        || rf.status === "no_results")) {
                    status("error",
                        "No se pudo asociar el contrato: "
                        + (rf.message || "el re-fetch no encontró/cacheó el contrato.")
                        + " (revisa colas/sv3 o credenciales Sigrid).");
                    if (valuateBtn) valuateBtn.disabled = true;
                    return;
                }
                hidden.value = real;                // 3) re-asegura la selección
                await triggerValuate();             //    guarda + valora + recarga
            } catch (exc) {
                status("error", "Error: " + (exc && exc.message || exc));
            }
        }
    }
    initContratoComboRemoto();

    // Valoracion INICIAL en segundo plano: la lanza el pipeline
    // (sv7 -> sv6 -> sv5) tras asociar el contrato, NO este boton. Si al
    // abrir el documento aun no hay valoracion pero ya hay un contrato
    // seleccionado, lo mas probable es que la valoracion inicial este en
    // curso: sondeamos y avisamos/refrescamos al terminar, sin que el
    // revisor tenga que pulsar nada. (El camino del boton "Valorar ahora"
    // sigue igual: sondea tras el click.)
    (function autoPollInitialValuation() {
        if (!valuateBtn) return;  // vista no editable: no hay nada que sondear
        const yaTieneValoracion =
            (valuateBtn.dataset.currentValId || "").trim() !== "";
        if (yaTieneValoracion) return;   // ya valorado: no hace falta sondear
        let codigo = "";
        try { codigo = collectSelectedContratoCodigo() || ""; } catch (_) {}
        if (!codigo) return;             // sin contrato: no se espera valoracion
        // Valoración en curso al cargar: el botón rojo queda DESACTIVADO
        // hasta que termine y la página se refresque sola.
        if (valuateBtn) {
            valuateBtn.disabled = true;
            valuateBtn.textContent = "Valorando…";
        }
        paintValuateStatus(
            "loading",
            "Valoracion en curso… la pagina se actualizara al terminar."
        );
        // baseline vacio: cualquier valoracion que aparezca dispara el refresco.
        pollUntilValued("", "");
    })();

    // --------------------------------------------------------------- //
    // Re-búsqueda manual de contratos (alert amarillo de "0 contratos")
    // --------------------------------------------------------------- //
    function paintStatus(kind, text) {
        if (!refetchStatus) return;
        refetchStatus.hidden = false;
        refetchStatus.className = "refetch-status refetch-" + kind;
        refetchStatus.textContent = text;
    }

    function setButtonsDisabled(disabled) {
        [saveAndRefetchBtn, refetchOnlyBtn].forEach(function (btn) {
            if (btn) btn.disabled = disabled;
        });
    }

    async function refetchContratos() {
        const response = await fetch(
            `/api/documents/${documentId}/re-fetch-contratos`,
            { method: "POST", headers: { "Content-Type": "application/json" } }
        );
        if (!response.ok) {
            let detail = response.statusText;
            try {
                const body = await response.json();
                detail = body.detail || detail;
            } catch (_) {}
            throw new Error(detail);
        }
        return response.json();
    }

    async function handleSaveAndRefetch() {
        // F-065 R22: volver a buscar revalora (descarta lo hecho a mano).
        if (!confirmarRevalorar()) return;
        setButtonsDisabled(true);
        paintStatus("info", "Guardando cambios…");
        try {
            const savePayload = collectPayload(false);
            const saveResp = await fetch(`/api/documents/${documentId}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(savePayload),
            });
            if (!saveResp.ok) {
                let detail = saveResp.statusText;
                try {
                    const body = await saveResp.json();
                    detail = body.detail || detail;
                } catch (_) {}
                paintStatus("error", "Error al guardar: " + detail);
                setButtonsDisabled(false);
                return;
            }
            paintStatus("info", "Consultando ERP…");
            const outcome = await refetchContratos();
            handleRefetchOutcome(outcome);
        } catch (exc) {
            paintStatus("error", "Error: " + (exc.message || exc));
            setButtonsDisabled(false);
        }
    }

    async function handleRefetchOnly() {
        // F-065 (O1, humano 2026-10-11): volver a buscar revalora y descarta lo
        // hecho a mano: misma confirmación que R22.
        if (!confirmarRevalorar()) return;
        setButtonsDisabled(true);
        paintStatus("info", "Consultando ERP…");
        try {
            const outcome = await refetchContratos();
            handleRefetchOutcome(outcome);
        } catch (exc) {
            paintStatus("error", "Error: " + (exc.message || exc));
            setButtonsDisabled(false);
        }
    }

    // FIX (jun 2026): tras un re-fetch, el sv3 puede haber canonizado la
    // cabecera (nombre de proveedor por CIF; nombre + dirección de la
    // obra) AUNQUE no haya devuelto contratos. Cuando count==0 no se
    // recarga la página, así que traemos el documento y refrescamos los
    // inputs + las etiquetas de los combos para que el revisor vea ya
    // los datos canónicos de Sigrid.
    async function refreshHeaderFromServer() {
        try {
            const resp = await fetch(
                `/api/documents/${documentId}`,
                { headers: { "Accept": "application/json" } }
            );
            if (!resp.ok) return;
            const doc = await resp.json();
            if (!doc) return;

            function setVal(id, value) {
                const el = document.getElementById(id);
                if (el) el.value = value || "";
            }
            setVal("proveedor_nombre", doc.proveedor_nombre);
            setVal("proveedor_cif", doc.proveedor_cif);
            setVal("obra_codigo", doc.obra_codigo);
            setVal("obra_nombre", doc.obra_nombre);
            setVal("obra_direccion", doc.obra_direccion);

            const provCombo = document.querySelector(
                '.combo[data-kind="proveedor"]'
            );
            if (provCombo) {
                const label = (doc.proveedor_nombre || "")
                    + (doc.proveedor_cif ? " — " + doc.proveedor_cif : "");
                provCombo.dataset.label = label;
                const inp = provCombo.querySelector(".combo-input");
                if (inp) inp.value = label;
            }
            const obraCombo = document.querySelector(
                '.combo[data-kind="obra"]'
            );
            if (obraCombo) {
                const label = (doc.obra_codigo || "")
                    + (doc.obra_nombre ? " — " + doc.obra_nombre : "");
                obraCombo.dataset.label = label;
                const inp = obraCombo.querySelector(".combo-input");
                if (inp) inp.value = label;
            }
        } catch (_) { /* best-effort: la cabecera queda como estaba */ }
    }

    // Modo COLAS (jun 2026): el re-fetch es ASÍNCRONO. sv4 publica en
    // q-persistencia y sv3 (worker, puede arrancar en frío) re-consulta
    // Sigrid + UPSERT de contratos en segundo plano. No hay resultado
    // inmediato (status="queued"), así que sondeamos el documento hasta
    // que aparezcan contratos (o se seleccione uno) y recargamos. Con
    // timeout para no quedarnos colgados si sv3 sigue sin encontrar nada.
    async function pollUntilContratosOrReload(baselineCount, maxMs) {
        const started = Date.now();
        const intervalMs = 3000;
        async function poll() {
            const elapsed = Date.now() - started;
            const secsLeft = Math.max(0, Math.ceil((maxMs - elapsed) / 1000));
            paintStatus(
                "info",
                "Re-búsqueda encolada. Esperando a Sigrid\u2026 (" + secsLeft + " s)"
            );
            try {
                const resp = await fetch(
                    `/api/documents/${documentId}`,
                    { headers: { "Accept": "application/json" } }
                );
                if (resp.ok) {
                    const doc = await resp.json();
                    const n = (doc && doc.contratos) ? doc.contratos.length : 0;
                    if (n > baselineCount
                        || (doc && doc.selected_contrato_codigo)) {
                        paintStatus("success", "Contratos actualizados. Recargando\u2026");
                        setTimeout(function () { window.location.reload(); }, 500);
                        return;
                    }
                }
            } catch (_) { /* reintenta en el siguiente tick */ }

            if (elapsed >= maxMs) {
                // Timeout: sv3 no devolvió contratos nuevos (puede ser
                // legítimo: CIF/obra sin contrato). Refrescamos la cabecera
                // en sitio (sv3 pudo canonizar proveedor/obra) y dejamos
                // reintentar.
                paintStatus(
                    "warning",
                    "Sin contratos nuevos por ahora. Cabecera actualizada; "
                    + "recarga o reintenta en unos segundos."
                );
                refreshHeaderFromServer();
                setButtonsDisabled(false);
                return;
            }
            setTimeout(poll, intervalMs);
        }
        poll();
    }

    function handleRefetchOutcome(outcome) {
        // Re-fetch asíncrono (colas): arranca el sondeo y sale.
        if (outcome && outcome.status === "queued") {
            setButtonsDisabled(true);
            paintStatus("info",
                "B\u00fasqueda de contratos en curso\u2026 esta secci\u00f3n "
                + "se actualizar\u00e1 sola en unos segundos.");
            fetch(
                `/api/documents/${documentId}`,
                { headers: { "Accept": "application/json" } }
            )
                .then(function (r) { return r.ok ? r.json() : null; })
                .then(function (doc) {
                    const base = (doc && doc.contratos)
                        ? doc.contratos.length : 0;
                    pollUntilContratosOrReload(base, 60000);
                })
                .catch(function () { pollUntilContratosOrReload(0, 60000); });
            return;
        }

        const kind = {
            found_single: "success",
            found_multiple: "success",
            no_results: "warning",
            skipped_missing_data: "warning",
            sigrid_error: "error",
        }[outcome.status] || "info";

        paintStatus(kind, outcome.message || "Sin mensaje.");
        if (outcome.count > 0) {
            setTimeout(function () { window.location.reload(); }, 700);
            return;
        }
        // Sin contratos: no se recarga, pero la cabecera puede haber
        // sido canonizada por el sv3 — refrescarla en sitio.
        refreshHeaderFromServer();
        setButtonsDisabled(false);
    }

    if (saveAndRefetchBtn) saveAndRefetchBtn.addEventListener("click", handleSaveAndRefetch);
    if (refetchOnlyBtn) refetchOnlyBtn.addEventListener("click", handleRefetchOnly);

    // F-052 D4-A / O-C1: «Guardar» relanzó la búsqueda (la ficha trae
    // #busqueda-buscando) por desfase o por falta de rastro. Sondeamos el
    // detalle hasta que el estado cambie (sv3 selló el resultado) y
    // recargamos sin ?buscando=1. Con tope, por si sv3 no llega.
    (function pollBusquedaRelanzada() {
        const marca = document.getElementById("busqueda-buscando");
        if (!marca) return;
        const estadoInicial = marca.dataset.estadoInicial || "desfasada";
        const started = Date.now();
        const maxMs = 60000;
        async function poll() {
            try {
                const resp = await fetch(
                    `/api/documents/${documentId}`,
                    { headers: { "Accept": "application/json" } }
                );
                if (resp.ok) {
                    const doc = await resp.json();
                    const bc = doc && doc.busqueda_contratos;
                    if (bc && bc.estado !== estadoInicial) {
                        const url = new URL(window.location.href);
                        url.searchParams.delete("buscando");
                        window.location.replace(url.toString());
                        return;
                    }
                }
            } catch (_) { /* reintenta en el siguiente tick */ }
            if (Date.now() - started >= maxMs) {
                marca.textContent = "La búsqueda está tardando más de lo "
                    + "normal: recarga la página en unos segundos o pulsa "
                    + "«Solo volver a buscar».";
                return;
            }
            setTimeout(poll, 3000);
        }
        setTimeout(poll, 3000);
    })();
})();

// ===================================================================== //
//  TANDA 2B — Columnas de tabla GENÉRICAS: reordenar + ancho + orden.    //
//                                                                         //
//  Reutilizable en cualquier <table> que declare:                        //
//    data-cols-store="clave"   -> prefijo localStorage (por usuario)      //
//    data-resizable="1"        -> permite redimensionar (requiere         //
//                                 <colgroup> con <col data-col data-w>)   //
//    data-sortable="1"         -> orden por columna en cliente (▲▼)       //
//  y, en cada <th>/<td>/<col>, data-col="clave". Columnas con            //
//  data-col-fixed no se mueven (p.ej. la columna sticky de acciones).     //
//  El ORDEN, ANCHO y ORDENACIÓN se guardan por usuario en localStorage    //
//  (claves distintas por tabla), de modo que el grid de líneas y la       //
//  tabla de la bandeja recuerdan su configuración por separado.          //
// ===================================================================== //
(function () {
    "use strict";
    var MIN_W = 56;

    function rj(k) { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } }
    function wj(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

    function enhanceTable(table) {
        if (!table) { return null; }
        var store = table.getAttribute("data-cols-store");
        if (!store) { return null; }
        var resizable = table.getAttribute("data-resizable") === "1";
        var sortable = table.getAttribute("data-sortable") === "1";
        var colgroup = table.querySelector("colgroup");
        var theadRows = [].slice.call(table.querySelectorAll("thead tr"));
        var headRow = null;
        for (var i = 0; i < theadRows.length; i++) {
            if (theadRows[i].querySelector("th[data-col]")) { headRow = theadRows[i]; break; }
        }
        if (!headRow) { return null; }
        var tbody = table.querySelector("tbody");

        var DEFAULT_ORDER = [].map.call(headRow.querySelectorAll("th[data-col]"),
            function (th) { return th.getAttribute("data-col"); });
        var FIXED = {};
        [].forEach.call(headRow.querySelectorAll("th[data-col]"), function (th) {
            if (th.hasAttribute("data-col-fixed")) { FIXED[th.getAttribute("data-col")] = true; }
        });
        var MOVABLE = DEFAULT_ORDER.filter(function (k) { return !FIXED[k]; });

        var LS_ORDER = store + ".order.v1";
        var LS_WIDTH = store + ".width.v1";
        var LS_SORT = store + ".sort.v1";

        function movableOrder() {
            var saved = rj(LS_ORDER);
            if (!Array.isArray(saved)) { return MOVABLE.slice(); }
            var known = {}; MOVABLE.forEach(function (k) { known[k] = true; });
            var out = saved.filter(function (k) { return known[k]; });
            MOVABLE.forEach(function (k) { if (out.indexOf(k) === -1) { out.push(k); } });
            return out;
        }
        function sequence() {
            var mo = movableOrder(); var mi = 0; var seq = [];
            DEFAULT_ORDER.forEach(function (k) {
                if (FIXED[k]) { seq.push(k); } else { seq.push(mo[mi++]); }
            });
            return seq;
        }
        function reorderParent(parent, seq) {
            if (!parent) { return; }
            var byCol = {};
            [].forEach.call(parent.children, function (n) {
                var k = n.getAttribute && n.getAttribute("data-col");
                if (k) { byCol[k] = n; }
            });
            seq.forEach(function (k) { if (byCol[k]) { parent.appendChild(byCol[k]); } });
        }
        function applyOrder() {
            var seq = sequence();
            reorderParent(colgroup, seq);
            theadRows.forEach(function (tr) { reorderParent(tr, seq); });
            if (tbody) {
                [].forEach.call(tbody.querySelectorAll("tr"), function (tr) {
                    if (tr.classList.contains("concilia-add") ||
                        tr.classList.contains("salmon-empty")) { return; }
                    if (tr.querySelector("td[data-col]")) { reorderParent(tr, seq); }
                });
            }
        }

        // ---------------- Anchos (solo resizable + colgroup) ------------- //
        function defW(k) {
            var col = colgroup && colgroup.querySelector('col[data-col="' + k + '"]');
            var d = col && Number(col.getAttribute("data-w"));
            return (isFinite(d) && d > 0) ? d : 120;
        }
        function widths() {
            var saved = rj(LS_WIDTH) || {}; var out = {};
            DEFAULT_ORDER.forEach(function (k) {
                var w = Number(saved[k]);
                out[k] = (isFinite(w) && w >= MIN_W) ? w : defW(k);
            });
            return out;
        }
        function applyWidths() {
            if (!colgroup) { return; }
            var W = widths(); var total = 0;
            DEFAULT_ORDER.forEach(function (k) {
                var w = W[k]; total += w;
                var col = colgroup.querySelector('col[data-col="' + k + '"]');
                if (col) { col.style.width = w + "px"; }
                var th = headRow.querySelector('th[data-col="' + k + '"]');
                if (th) { th.style.width = w + "px"; }
            });
            table.style.width = total + "px";
        }
        function syncTableWidth() {
            if (!colgroup) { return; }
            var total = 0;
            [].forEach.call(colgroup.querySelectorAll("col[data-col]"), function (col) {
                total += parseFloat(col.style.width) || 0;
            });
            if (total) { table.style.width = total + "px"; }
        }

        // ---------------- Ordenación cliente (▲▼) ------------------------ //
        function getSort() { var s = rj(LS_SORT); return (s && s.col) ? s : null; }
        function cellVal(tr, col, type) {
            var td = tr.querySelector('td[data-col="' + col + '"]');
            if (!td) { return type === "num" ? -Infinity : ""; }
            var inp = td.querySelector("input");
            var raw = inp ? inp.value : td.getAttribute("data-sort-value");
            if (raw === null || raw === undefined) { raw = td.textContent || ""; }
            if (type === "num") {
                var n = parseFloat(String(raw).replace(",", "."));
                return isFinite(n) ? n : -Infinity;
            }
            return String(raw).trim().toLowerCase();
        }
        function sortRows(col, dir) {
            if (!tbody) { return; }
            var th = headRow.querySelector('th[data-col="' + col + '"]');
            var type = (th && th.getAttribute("data-sort-type") === "num") ? "num" : "text";
            var rows = [].slice.call(tbody.querySelectorAll("tr")).filter(function (tr) {
                return tr.querySelector("td[data-col]") &&
                    !tr.classList.contains("salmon-empty") &&
                    !tr.classList.contains("concilia-add");
            });
            rows.sort(function (a, b) {
                var va = cellVal(a, col, type), vb = cellVal(b, col, type);
                if (va < vb) { return dir === "asc" ? -1 : 1; }
                if (va > vb) { return dir === "asc" ? 1 : -1; }
                return 0;
            });
            rows.forEach(function (tr) { tbody.appendChild(tr); });
        }
        function applySortIndicator() {
            [].forEach.call(headRow.querySelectorAll("th[data-col]"), function (th) {
                th.classList.remove("sorted-asc", "sorted-desc");
            });
            var s = getSort(); if (!s) { return; }
            var th = headRow.querySelector('th[data-col="' + s.col + '"]');
            if (!th) { return; }
            th.classList.add(s.dir === "asc" ? "sorted-asc" : "sorted-desc");
            sortRows(s.col, s.dir);
        }

        // ---------------- Cableado de interacciones ---------------------- //
        function wireResize() {
            var rz = null;
            headRow.addEventListener("mousedown", function (ev) {
                var h = ev.target.closest ? ev.target.closest(".col-resizer") : null;
                if (!h) { return; }
                var th = h.closest("th[data-col]"); if (!th) { return; }
                ev.preventDefault();
                var k = th.getAttribute("data-col");
                var col = colgroup.querySelector('col[data-col="' + k + '"]');
                rz = { k: k, col: col, th: th, x: ev.clientX, w: th.getBoundingClientRect().width };
                document.body.classList.add("col-resizing");
            });
            document.addEventListener("mousemove", function (ev) {
                if (!rz) { return; }
                var w = Math.max(MIN_W, Math.round(rz.w + (ev.clientX - rz.x)));
                if (rz.col) { rz.col.style.width = w + "px"; }
                rz.th.style.width = w + "px"; rz._w = w;
                syncTableWidth();
            });
            document.addEventListener("mouseup", function () {
                if (!rz) { return; }
                if (rz._w) { var W = widths(); W[rz.k] = rz._w; wj(LS_WIDTH, W); }
                rz = null; document.body.classList.remove("col-resizing");
            });
        }
        function wireReorder() {
            var dragKey = null;
            function cleanup() {
                dragKey = null;
                [].forEach.call(headRow.querySelectorAll("th"), function (t) {
                    t.classList.remove("col-dragging"); t.classList.remove("col-drop-target");
                });
            }
            headRow.addEventListener("dragstart", function (ev) {
                var th = ev.target.closest ? ev.target.closest("th[data-col]") : null;
                if (!th) { return; }
                if (FIXED[th.getAttribute("data-col")]) { ev.preventDefault(); return; }
                if (ev.target.closest && ev.target.closest(".col-resizer")) { ev.preventDefault(); return; }
                dragKey = th.getAttribute("data-col");
                th.classList.add("col-dragging");
                headRow._didDrag = false;
                try { ev.dataTransfer.effectAllowed = "move"; ev.dataTransfer.setData("text/plain", dragKey); } catch (e) {}
            });
            headRow.addEventListener("dragover", function (ev) {
                if (!dragKey) { return; }
                ev.preventDefault();
                try { ev.dataTransfer.dropEffect = "move"; } catch (e) {}
                var th = ev.target.closest ? ev.target.closest("th[data-col]") : null;
                [].forEach.call(headRow.querySelectorAll("th"), function (t) { t.classList.remove("col-drop-target"); });
                if (th && !FIXED[th.getAttribute("data-col")] &&
                    th.getAttribute("data-col") !== dragKey) { th.classList.add("col-drop-target"); }
            });
            headRow.addEventListener("drop", function (ev) {
                if (!dragKey) { return; }
                ev.preventDefault();
                var th = ev.target.closest ? ev.target.closest("th[data-col]") : null;
                if (th && !FIXED[th.getAttribute("data-col")]) {
                    var target = th.getAttribute("data-col");
                    if (target && target !== dragKey) {
                        var mo = movableOrder();
                        var from = mo.indexOf(dragKey), to = mo.indexOf(target);
                        if (from !== -1 && to !== -1) {
                            mo.splice(from, 1); mo.splice(to, 0, dragKey);
                            wj(LS_ORDER, mo); applyOrder();
                            if (resizable && colgroup) { applyWidths(); }
                        }
                    }
                }
                headRow._didDrag = true;
                setTimeout(function () { headRow._didDrag = false; }, 0);
                cleanup();
            });
            headRow.addEventListener("dragend", function () {
                headRow._didDrag = true;
                setTimeout(function () { headRow._didDrag = false; }, 0);
                cleanup();
            });
        }
        function wireSort() {
            headRow.addEventListener("click", function (ev) {
                if (ev.target.closest && ev.target.closest(".col-resizer")) { return; }
                if (headRow._didDrag) { return; }
                var th = ev.target.closest ? ev.target.closest("th[data-col]") : null;
                if (!th) { return; }
                var col = th.getAttribute("data-col");
                var s = getSort(); var dir = "asc";
                if (s && s.col === col) { dir = s.dir === "asc" ? "desc" : "asc"; }
                wj(LS_SORT, { col: col, dir: dir });
                applySortIndicator();
            });
        }

        // ---------------- Arranque --------------------------------------- //
        applyOrder();
        if (resizable && colgroup) { applyWidths(); }
        if (sortable) { applySortIndicator(); }
        wireReorder();
        if (resizable && colgroup) { wireResize(); }
        if (sortable) { wireSort(); }

        return {
            reset: function () {
                try {
                    localStorage.removeItem(LS_ORDER);
                    localStorage.removeItem(LS_WIDTH);
                    localStorage.removeItem(LS_SORT);
                } catch (e) {}
                applyOrder();
                if (resizable && colgroup) { applyWidths(); }
                if (sortable) { applySortIndicator(); }
            }
        };
    }

    // Aplicar a las tablas con configuración: grid de líneas (detalle) y
    // tabla de la bandeja (lista). Cada una recuerda su layout por separado.
    var gridApi = enhanceTable(document.getElementById("lines-table"));
    [].forEach.call(document.querySelectorAll('table[data-cols-store]'), function (t) {
        if (t.id === "lines-table") { return; }
        enhanceTable(t);
    });

    // Botón «↺ Columnas» del detalle: restablece el grid de líneas.
    var resetBtn = document.getElementById("reset-cols-btn");
    if (resetBtn && gridApi) {
        resetBtn.addEventListener("click", function () { gridApi.reset(); });
    }
})();

// ===================================================================== //
//  TANDA 2B — Atajo de teclado del grid de líneas: F8.                  //
//    F8 = copiar a la celda en foco el valor de la celda de ARRIBA       //
//         (misma columna, fila salmón anterior). Marca la fila como       //
//         editada (no guarda hasta pulsar «Guardar»).                    //
//    F7 ya no duplica (F-065 R29): abre «Dividir» (wireDividir).       //
// ===================================================================== //
(function () {
    "use strict";
    var table = document.getElementById("lines-table");
    if (!table) { return; }

    function prevSalmonRow(tr) {
        var p = tr.previousElementSibling;
        while (p && !(p.classList.contains("conciliacion-row") && p.querySelector("td[data-col]"))) {
            p = p.previousElementSibling;
        }
        return p;
    }

    document.addEventListener("keydown", function (ev) {
        var active = document.activeElement;
        var inGridInput = active && active.classList &&
            active.classList.contains("js-cedit") && table.contains(active);

        if (ev.key === "F8") {
            if (!inGridInput) { return; }
            var td = active.closest("td[data-col]");
            var row = active.closest("tr.conciliacion-row");
            if (!td || !row) { return; }
            var col = td.getAttribute("data-col");
            var prev = prevSalmonRow(row);
            if (!prev) { return; }
            var ptd = prev.querySelector('td[data-col="' + col + '"]');
            if (!ptd) { return; }
            var pinp = ptd.querySelector(".js-cedit");
            var val = pinp ? pinp.value : ((ptd.getAttribute("data-sort-value") || "").trim());
            ev.preventDefault();
            active.value = val;
            active.dispatchEvent(new Event("input", { bubbles: true }));
            active.focus();
        }
    });
})();

// ------------------------------------------------------------------- //
// DESHACER por albarán (jul 2026): pill flotante SOLO en el detalle.
// El widget lleva el document_id en data-document-id y lo manda en
// cada llamada: el servidor lista/deshace únicamente lo hecho en ESE
// albarán (lo de otro albarán se deshace entrando en el suyo). Ids
// undo-global-* para no chocar con #undo-btn del detalle (deshacer
// local de ediciones NO guardadas).
// ------------------------------------------------------------------- //
(function wireUndoGlobal() {
    var widget = document.getElementById("undo-global-widget");
    if (!widget) return;
    var docId = widget.getAttribute("data-document-id") || "";
    if (!docId) return; // sin albarán no hay historial que enseñar
    var qs = "?document_id=" + encodeURIComponent(docId);
    var btn = document.getElementById("undo-global-btn");
    var toggle = document.getElementById("undo-global-toggle");
    var panel = document.getElementById("undo-global-panel");
    var lista = document.getElementById("undo-global-list");
    var cnt = document.getElementById("undo-global-count");

    function etiquetaAccion(a) {
        return ({
            linea_edit: "Línea",
            linea_borrar: "Borrar",
            linea_add: "Añadir",
            conciliar: "Casar",
            guardar: "Guardar",
            almacen: "Almacén",
            producto: "Producto",
            dividir: "Dividir",
            cabecera: "Cabecera",  // F-116 R28: el autoguardado de la cabecera
        })[a] || "Cambio";
    }

    function refrescar() {
        fetch("/api/undo/list" + qs, { headers: { Accept: "application/json" } })
            .then(function (r) { return r.json(); })
            .then(function (data) {
                var items = (data && data.items) || [];
                if (!items.length) { widget.hidden = true; return; }
                widget.hidden = false;
                if (cnt) cnt.textContent = " (" + items.length + ")";
                if (!lista) return;
                lista.innerHTML = "";
                items.forEach(function (it, i) {
                    var li = document.createElement("li");
                    li.className = "undo-item" + (i === 0 ? " undo-next" : "");
                    var tag = document.createElement("span");
                    tag.className = "undo-tag";
                    tag.textContent = etiquetaAccion(it.action);
                    li.appendChild(tag);
                    li.appendChild(
                        document.createTextNode(" " + (it.description || ""))
                    );
                    lista.appendChild(li);
                });
            })
            .catch(function () {});
    }

    if (btn) {
        btn.addEventListener("click", function () {
            btn.disabled = true;
            fetch("/api/undo" + qs, {
                method: "POST",
                headers: { Accept: "application/json" },
            })
                .then(function (r) { return r.json(); })
                .then(function (res) {
                    if (res && res.ok) {
                        window.location.reload(); // refleja lo revertido
                    } else {
                        if (res && res.error) alert(res.error);
                        btn.disabled = false;
                        refrescar();
                    }
                })
                .catch(function () { btn.disabled = false; });
        });
    }
    if (toggle && panel) {
        toggle.addEventListener("click", function (ev) {
            ev.stopPropagation();
            panel.hidden = !panel.hidden;
            if (!panel.hidden) refrescar();
        });
        document.addEventListener("click", function () {
            panel.hidden = true;
        });
        panel.addEventListener("click", function (ev) { ev.stopPropagation(); });
    }
    // F-116 R28: cada autoguardado que va bien es una entrada más del
    // historial; el widget se refresca sin recargar la ficha.
    document.addEventListener("autoguardado", refrescar);
    refrescar();
})();

// ------------------------------------------------------------------- //
// BORRADO EN BLOQUE (jul 2026): casillas por fila en la bandeja +
// casilla "todos" de cabecera + boton con contador en la fila de
// filtros. Al confirmar, rellena el formulario oculto con los ids
// (CSV) y lo envia: el servidor hace soft-delete (papelera) y
// redirige con el mensaje. Solo existe en la vista de activos.
// ------------------------------------------------------------------- //
(function wireBulkDelete() {
    var form = document.getElementById("bulkDeleteForm");
    var btn = document.getElementById("bulkDeleteBtn");
    if (!form || !btn) return;
    var all = document.getElementById("selAllDocs");
    function cajas() {
        return [].slice.call(document.querySelectorAll(".sel-doc"));
    }
    function marcadas() {
        return cajas().filter(function (c) { return c.checked; });
    }
    function refrescar() {
        var n = marcadas().length;
        btn.disabled = !n;
        btn.textContent = "\uD83D\uDDD1 " + n;
        btn.title = n
            ? "Mover " + n + " albar\u00e1n(es) a la papelera"
            : "Marca alg\u00fan albar\u00e1n para borrar en bloque";
        if (all) {
            var total = cajas().length;
            all.checked = total > 0 && n === total;
            all.indeterminate = n > 0 && n < total;
        }
    }
    if (all) {
        all.addEventListener("change", function () {
            cajas().forEach(function (c) { c.checked = all.checked; });
            refrescar();
        });
    }
    document.addEventListener("change", function (ev) {
        if (ev.target && ev.target.classList &&
            ev.target.classList.contains("sel-doc")) { refrescar(); }
    });
    btn.addEventListener("click", function () {
        var sel = marcadas();
        if (!sel.length) return;
        var ok = window.confirm(
            "\u00bfMover " + sel.length + " albar\u00e1n(es) a la " +
            "papelera? Podr\u00e1s restaurarlos despu\u00e9s desde la papelera."
        );
        if (!ok) return;
        form.querySelector("input[name=ids]").value = sel
            .map(function (c) { return c.value; })
            .join(",");
        btn.disabled = true;
        form.submit();
    });
    refrescar();
})();

// ------------------------------------------------------------------- //
// F-053 R41: producto Sigrid de una línea sin vincular. Al cambiar el
// selector se guarda (null = por defecto) y se recarga para ver el
// deshacer. Con alta bloqueante el servidor responde 409 con el aviso.
// ------------------------------------------------------------------- //
(function () {
    [].forEach.call(document.querySelectorAll(".js-producto-sigrid"), function (sel) {
        sel.addEventListener("change", async function () {
            const doc = sel.dataset.documentId;
            const vid = sel.dataset.valuationLineId;
            sel.disabled = true;
            try {
                const resp = await fetch(
                    `/api/documents/${doc}/lineas-valoradas/${vid}/producto-sigrid`,
                    {
                        method: "POST",
                        headers: { "Content-Type": "application/json", "Accept": "application/json" },
                        body: JSON.stringify({ producto: sel.value || null }),
                    }
                );
                if (!resp.ok) {
                    let msg = "No se pudo guardar el producto.";
                    try { const j = await resp.json(); if (j && j.detail) msg = j.detail; } catch (e) {}
                    window.alert(msg);
                }
                window.location.reload();
            } catch (e) {
                window.alert("Error de red guardando el producto.");
                sel.disabled = false;
            }
        });
    });
})();
// ------------------------------------------------------------------- //
// F-077 R19: con el panel del alta en «Alta en curso…» (data-fase), la
// ficha pregunta la fase cada 3 s fijos a una ruta de solo lectura (R18) y
// recarga UNA vez cuando deja de estar en curso. setTimeout encadenado
// (nunca setInterval: una respuesta lenta no apila peticiones). Un error de
// red, una respuesta no ok o un JSON ilegible no paran; un 404 sí. El tope de
// 5 min lo decide el servidor. Bloque autónomo: la ficha aprobada no monta el
// bloque de edición.
// ------------------------------------------------------------------- //
(function () {
    const SONDEO_ALTA_MS = 3000;

    function sondearAltaEnCurso(panel) {
        if (!panel || panel.dataset.fase !== "en_curso") { return; }
        const url = `/api/documents/${encodeURIComponent(panel.dataset.documentId || "")}/alta-sigrid/fase`;
        function programar() { setTimeout(consultar, SONDEO_ALTA_MS); }
        async function consultar() {
            let datos = null;
            try {
                const resp = await fetch(url, { headers: { "Accept": "application/json" } });
                if (resp.status === 404) { return; }
                if (resp.ok) { datos = await resp.json(); }
            } catch (e) {
                datos = null;
            }
            if (!datos || typeof datos.fase !== "string" || datos.fase === "en_curso") {
                programar();
                return;
            }
            window.location.reload();
        }
        programar();
    }

    sondearAltaEnCurso(document.getElementById("alta-sigrid"));
})();
