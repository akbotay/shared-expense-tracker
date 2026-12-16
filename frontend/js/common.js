(function () {
    function el(tag, options = {}, ...children) {
        const node = document.createElement(tag);
        for (const [key, value] of Object.entries(options)) {
            if (value === undefined || value === null || value === false) continue;
            if (key === 'text') node.textContent = value;
            else if (key === 'class') node.className = value;
            else node.setAttribute(key, value === true ? '' : value);
        }
        for (const child of children) if (child) node.append(child);
        return node;
    }

    function icon(name) {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('class', 'icon');
        svg.setAttribute('aria-hidden', 'true');
        const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
        use.setAttribute('href', 'assets/icons.svg#' + name);
        svg.append(use);
        return svg;
    }
    function showState(boxId, name, message) {
        const box = document.getElementById(boxId);
        if (!box) return;
        box.querySelectorAll('[data-state]').forEach(item => {
            const active = item.dataset.state === name;
            item.hidden = !active;
            if (active && message) {
                const target = item.querySelector('[data-message]') || item;
                target.textContent = message;
            }
        });
        const noMatch = box.querySelector('[data-search-empty]');
        if (noMatch) noMatch.hidden = true;
    }

    let toastTimer;
    function toast(message, isError = false) {
        const node = document.getElementById('toast');
        if (!node) return;
        node.textContent = message;
        node.classList.toggle('error', isError);
        node.hidden = false;
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => { node.hidden = true; }, 3500);
    }
    async function withBusy(form, work) {
        const button = form.querySelector('[type="submit"]');
        if (button && button.disabled) return;
        const label = button ? Array.from(button.childNodes).map(node => node.cloneNode(true)) : [];
        if (button) { button.disabled = true; button.setAttribute('aria-busy', 'true'); button.textContent = 'Saving…'; }
        try {
            return await work();
        } finally {
            if (button) { button.disabled = false; button.removeAttribute('aria-busy'); button.replaceChildren(...label); }
        }
    }

    function formatDate(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return '';
        return date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
    }

    function initial(name) {
        return (String(name || '?').trim()[0] || '?').toUpperCase();
    }

    function money(tiyn, signed = false) {
        const prefix = tiyn < 0 ? '−' : signed && tiyn > 0 ? '+' : '';
        return prefix + (Math.abs(tiyn) / 100).toLocaleString('en-US', { maximumFractionDigits: 2 }) + ' ₸';
    }

    function balanceClass(tiyn) {
        return tiyn > 0 ? 'positive' : tiyn < 0 ? 'negative' : 'neutral';
    }

    window.UI = { money, balanceClass, el, icon, showState, toast, withBusy, formatDate, initial };
})();
