(function () {
    if (document.body.dataset.page !== 'dashboard' || !window.Auth) return;
    const { el, icon, showState, toast, withBusy, money, balanceClass } = UI;
    const list = document.getElementById('group-list');
    let groups = [];

    function groupCard(group) {
        return el('a', { class: 'group-card', href: 'group.html?id=' + encodeURIComponent(group.id) },
            el('div', { class: 'row' }, el('span', { class: 'group-icon' }, icon('wallet')), icon('arrow-right')),
            el('h3', { text: group.name }),
            el('p', { class: 'small muted', text: group.member_count + ' members · ' + group.expense_count + ' expenses' }),
            el('div', { class: 'group-bottom' },
                el('span', { class: 'small muted', text: 'Your balance' }),
                el('strong', { class: balanceClass(group.balance_tiyn), text: money(group.balance_tiyn, true) })));
    }

    function applySearch() {
        const query = document.getElementById('group-search').value.trim().toLowerCase();
        let matches = 0;
        for (const card of list.children) {
            card.hidden = !card.textContent.toLowerCase().includes(query);
            if (!card.hidden) matches++;
        }
        document.querySelector('#group-state [data-search-empty]').hidden = !query || !groups.length || matches > 0;
    }

    async function load() {
        showState('group-state', 'loading');
        list.replaceChildren();
        groups = [];
        try {
            await Auth.get();
            groups = await API.listGroups();
            list.replaceChildren(...groups.map(groupCard));
            document.getElementById('group-count').textContent = '(' + groups.length + ')';
            document.getElementById('total-expenses').textContent = money(groups.reduce((sum, g) => sum + g.total_tiyn, 0));
            document.getElementById('owed').textContent = money(groups.reduce((sum, g) => sum + Math.max(0, g.balance_tiyn), 0));
            document.getElementById('owe').textContent = money(groups.reduce((sum, g) => sum + Math.max(0, -g.balance_tiyn), 0));
            showState('group-state', groups.length ? 'none' : 'empty');
            applySearch();
        } catch (error) {
            for (const id of ['total-expenses', 'owed', 'owe']) document.getElementById(id).textContent = '–';
            document.getElementById('group-count').textContent = '';
            showState('group-state', 'error', error.message);
        }
    }

    function setupForm(formId, send, message) {
        const form = document.getElementById(formId);
        form.addEventListener('submit', event => {
            event.preventDefault();
            const feedback = document.getElementById(form.dataset.feedback);
            feedback.textContent = '';
            withBusy(form, async () => {
                try {
                    const group = await send(new FormData(form));
                    form.reset();
                    form.closest('dialog').close();
                    toast(message);
                    location.href = 'group.html?id=' + encodeURIComponent(group.id);
                } catch (error) {
                    feedback.textContent = error.message;
                }
            });
        });
    }

    document.getElementById('group-search').addEventListener('input', applySearch);
    document.querySelector('#group-state [data-retry]').addEventListener('click', load);
    setupForm('create-form', data => API.createGroup(String(data.get('name')).trim()), 'Group created.');
    setupForm('join-form', data => API.joinGroup(String(data.get('code')).trim().toUpperCase()), 'You joined the group.');
    load();
})();
