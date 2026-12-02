/**
 * Busta prefincata:
 * - riduce il font del nominativo Cliente se non entra con Ripar. (solo orizzontale sul testo).
 * - descrizione: usa l'altezza verticale residua nello slip, riduce il font se serve,
 *   senza spostare barcode né la metà inferiore (posizione fissa).
 */
(function (root) {
    function fitBustaClienteNames(doc) {
        doc = doc || document;
        var win = doc.defaultView || root;
        if (!win || !doc.querySelectorAll) {
            return;
        }

        var nodes = doc.querySelectorAll(
            ".busta-row-cliente.has-riparatore .busta-row-main .busta-value"
        );
        Array.prototype.forEach.call(nodes, function (el) {
            if (!el || !String(el.textContent || "").trim()) {
                return;
            }

            var computed = win.getComputedStyle(el);
            var size = parseFloat(computed.fontSize);
            if (!size || !isFinite(size)) {
                return;
            }

            // Minimo ~9pt: riduce solo se serve, senza scendere troppo.
            var minSize = Math.max(12, size * 0.82);
            el.style.whiteSpace = "nowrap";
            el.style.overflow = "hidden";
            el.style.textOverflow = "clip";

            var guard = 0;
            while (el.scrollWidth > el.clientWidth + 1 && size > minSize && guard < 48) {
                size -= 0.4;
                el.style.fontSize = size.toFixed(2) + "px";
                guard += 1;
            }

            if (el.scrollWidth > el.clientWidth + 1) {
                el.style.textOverflow = "ellipsis";
            }
        });
    }

    function mmToPx(win, mm) {
        var probe = win.document.createElement("div");
        probe.style.cssText =
            "position:absolute;left:-9999px;top:0;height:" + mm + "mm;width:0;visibility:hidden;";
        win.document.body.appendChild(probe);
        var px = probe.getBoundingClientRect().height;
        win.document.body.removeChild(probe);
        return px || mm * 3.78;
    }

    function availableDescrHeightPx(el, win) {
        var slip = el.closest(".busta-slip");
        if (!slip) {
            return 0;
        }
        var slipRect = slip.getBoundingClientRect();
        var elRect = el.getBoundingClientRect();
        // Piccolo margine di sicurezza sul fondo dello slip (non sulla parte B).
        var bottomPad = mmToPx(win, 1.2);
        return Math.max(0, slipRect.bottom - elRect.top - bottomPad);
    }

    function compactDescrizione(text, flattenNewlines) {
        var value = String(text || "")
            .replace(/\r\n/g, "\n")
            .replace(/\r/g, "\n");
        if (flattenNewlines) {
            // Solo parte A: toglie i CR/LF e unisce in un unico flusso (font più grande).
            return value.replace(/\s+/g, " ").trim();
        }
        return value
            .replace(/[ \t]+\n/g, "\n")
            .replace(/\n{2,}/g, "\n")
            .replace(/^\n+|\n+$/g, "");
    }

    function fitBustaDescrizione(el) {
        if (!el) {
            return;
        }
        var win = el.ownerDocument.defaultView || root;
        var original = String(el.getAttribute("data-busta-descr-full") || el.textContent || "");
        if (!el.getAttribute("data-busta-descr-full")) {
            el.setAttribute("data-busta-descr-full", original);
        }
        var isParteA = !!(el.closest && el.closest(".busta-slip--a"));
        // Parte A: niente a capo → più spazio verticale → font più grande.
        // Parte B: mantiene i paragrafi (solo righe vuote doppie).
        var full = compactDescrizione(original, isParteA);
        el.textContent = full;
        el.style.fontSize = "";
        el.style.lineHeight = "";
        el.style.maxHeight = "";
        if (!full.trim()) {
            return;
        }

        var available = availableDescrHeightPx(el, win);
        if (!(available > 0)) {
            return;
        }

        // Solo altezza verticale: non tocca left/width/transform del barcode o della parte B.
        el.style.maxHeight = available.toFixed(2) + "px";
        el.style.overflow = "hidden";

        if (el.scrollHeight <= el.clientHeight + 1) {
            return;
        }

        var computed = win.getComputedStyle(el);
        var size = parseFloat(computed.fontSize);
        if (!size || !isFinite(size)) {
            return;
        }
        var baseLine = parseFloat(computed.lineHeight);
        if (!baseLine || !isFinite(baseLine)) {
            baseLine = size * 1.2;
        }
        var lineRatio = Math.min(1.2, baseLine / size);
        // Riduce solo il corpo del testo per farlo entrare in altezza.
        var minSize = Math.max(8, size * 0.55);
        var guard = 0;
        while (el.scrollHeight > el.clientHeight + 1 && size > minSize && guard < 80) {
            size -= 0.3;
            el.style.fontSize = size.toFixed(2) + "px";
            el.style.lineHeight = (size * lineRatio).toFixed(2) + "px";
            guard += 1;
        }

        if (el.scrollHeight <= el.clientHeight + 1) {
            return;
        }

        // Ultima risorsa: taglia in verticale, senza spostare barcode / parte B.
        var low = 0;
        var high = full.length;
        var best = "";
        while (low <= high) {
            var mid = (low + high) >> 1;
            var candidate = full.slice(0, mid).replace(/\s+$/g, "");
            el.textContent = candidate ? candidate + "…" : "…";
            if (el.scrollHeight <= el.clientHeight + 1) {
                best = el.textContent;
                low = mid + 1;
            } else {
                high = mid - 1;
            }
        }
        el.textContent = best || "…";
    }

    function fitBustaDescrizioni(doc) {
        doc = doc || document;
        if (!doc.querySelectorAll) {
            return;
        }
        Array.prototype.forEach.call(
            doc.querySelectorAll(".busta-slip--a .busta-descr, .busta-slip--b .busta-descr"),
            fitBustaDescrizione
        );
    }

    function fitBustaPrintText(doc) {
        fitBustaClienteNames(doc);
        fitBustaDescrizioni(doc);
    }

    root.labrepairFitBustaClienteNames = fitBustaClienteNames;
    root.labrepairClipBustaDescrizioni = fitBustaDescrizioni;
    root.labrepairFitBustaDescrizioni = fitBustaDescrizioni;
    root.labrepairFitBustaPrintText = fitBustaPrintText;
})(typeof window !== "undefined" ? window : this);
