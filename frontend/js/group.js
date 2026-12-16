(function () {
    if (document.body.dataset.page !== 'group' || !window.Auth) return;
    const { el, icon, showState, toast, withBusy, formatDate, initial, money, balanceClass } = UI;
    const $ = id => document.getElementById(id);
    const groupId = new URLSearchParams(location.search).get('id');
    const list = $('expense-list');
    const form = $('expense-form');
    const deleteForm = $('delete-form');
    let group, me;
    let expenses = [];

    function expenseRow(expense) {
        const actions = el('div', { class: 'actions' });
        if (expense.can_edit) actions.append(el('button', { class: 'icon-btn', type: 'button', 'data-edit': true, 'aria-label': 'Edit ' + expense.description }, icon('edit')));
        if (expense.can_delete) actions.append(el('button', { class: 'icon-btn delete', type: 'button', 'data-delete': true, 'aria-label': 'Delete ' + expense.description }, icon('trash')));
        return el('article', { class: 'expense-row', 'data-expense-id': expense.id },
            el('span', { class: 'expense-icon' }, icon('receipt')),
            el('div', { class: 'grow' }, el('h3', { text: expense.description }),
                el('p', { class: 'meta', text: 'Paid by ' + expense.payer_name + ' · ' + expense.shares.length + ' participants · ' + formatDate(expense.created_at) }),
                el('details', { class: 'share-details' },
                    el('summary', { text: 'View shares' }),
                    ...expense.shares.map(share => el('p', { class: 'small muted', text: share.name + ': ' + money(share.amount_tiyn) })))),
            el('span', { class: 'money', text: money(expense.amount_tiyn) }), actions);
    }

    function renderExpenses() {
        const query = $('expense-search').value.trim().toLowerCase();
        const shown = expenses.filter(e => (e.description + ' ' + e.payer_name).toLowerCase().includes(query));
        list.replaceChildren(...shown.map(expenseRow));
        showState('expense-state', expenses.length ? 'none' : 'empty');
        $('expense-state').querySelector('[data-search-empty]').hidden = !expenses.length || shown.length > 0;
    }

    function renderGroup() {
        document.title = group.name + ' | Shared Expense Tracker';
        $('crumb-name').textContent = group.name;
        $('group-title').textContent = group.name;
        $('group-code').textContent = group.join_code;
        $('group-role').textContent = group.role === 'manager' ? 'Group manager' : 'Group member';
        $('member-count').textContent = group.member_count + ' members';
        $('group-total').textContent = money(group.total_tiyn);
        $('your-balance').textContent = money(group.balance_tiyn, true);
        $('your-balance').className = 'stat-value ' + balanceClass(group.balance_tiyn);
        $('expense-count').textContent = group.expense_count;
        $('add-expense').hidden = false;
        $('member-list').replaceChildren(...group.members.map(member => el('div', { class: 'member-row' },
            el('span', { class: 'avatar', 'aria-hidden': 'true', text: initial(member.name) }),
            el('div', { class: 'grow' }, el('strong', { text: member.name }), el('p', { class: 'small muted', text: member.role === 'manager' ? 'Group manager' : 'Group member' })),
            member.user_id === me.id ? el('span', { class: 'pill', text: 'You' }) : null)));
        $('balance-list').replaceChildren(...group.members.map(member => el('div', { class: 'balance-row' },
            el('span', { class: 'avatar', 'aria-hidden': 'true', text: initial(member.name) }),
            el('div', { class: 'grow' }, el('strong', { text: member.name }),
                member.user_id === me.id ? el('span', { class: 'pill', text: 'You' }) : null,
                el('p', { class: 'small muted', text: member.balance_tiyn > 0 ? 'Is owed money' : member.balance_tiyn < 0 ? 'Owes money' : 'Settled' })),
            el('span', { class: 'money ' + balanceClass(member.balance_tiyn), text: money(member.balance_tiyn, true) }))));
    }

    async function load() {
        $('group-error').hidden = true;
        $('group-content').hidden = false;
        $('add-expense').hidden = true;
        group = null;
        list.replaceChildren();
        showState('expense-state', 'loading');
        try {
            me = await Auth.get();
            if (!groupId) throw new ApiError(404, 'No group selected.');
            group = await API.getGroup(groupId);
            expenses = group.expenses;
            renderGroup();
            renderExpenses();
        } catch (error) {
            group = null;
            $('group-content').hidden = true;
            $('group-error').hidden = false;
            $('group-error-text').textContent = error.message;
        }
    }

    function openExpense(expense) {
        if (!group) return;
        form.reset();
        form.elements.expense_id.value = expense ? expense.id : '';
        $('expense-dialog-title').textContent = expense ? 'Edit expense' : 'Add expense';
        $('expense-error').textContent = '';
        form.elements.description.value = expense ? expense.description : '';
        form.elements.amount.value = expense ? expense.amount : '';
        $('expense-payer').replaceChildren(...group.members.map(m => el('option', { value: m.user_id, text: m.name })));
        form.elements.payer_id.value = String(expense ? expense.payer_id : me.id);
        const selected = expense ? expense.shares.map(s => s.user_id) : group.members.map(m => m.user_id);
        $('participants').replaceChildren(...group.members.map(m => {
            const input = el('input', { type: 'checkbox', name: 'participant_ids', value: m.user_id });
            input.checked = selected.includes(m.user_id);
            return el('label', { class: 'participant' }, input, el('span', { text: m.name }));
        }));
        $('expense-dialog').showModal();
        form.elements.description.focus();
    }

    $('add-expense').addEventListener('click', () => openExpense());
    form.addEventListener('submit', event => {
        event.preventDefault();
        const data = new FormData(form);
        const participants = data.getAll('participant_ids').map(Number);
        const error = $('expense-error');
        error.textContent = '';
        if (!participants.length) {
            error.textContent = 'Select at least one participant.';
            return;
        }
        const payload = { description: data.get('description').trim(), amount: Number(data.get('amount')), payer_id: Number(data.get('payer_id')), participant_ids: participants };
        const id = data.get('expense_id');
        withBusy(form, async () => {
            try {
                if (id) await API.updateExpense(id, payload);
                else await API.createExpense(groupId, payload);
                $('expense-dialog').close();
                toast(id ? 'Expense updated.' : 'Expense added.');
                await load();
                selectTab($('tab-expenses'));
            } catch (failure) {
                error.textContent = failure.message;
            }
        });
    });

    list.addEventListener('click', event => {
        const row = event.target.closest('[data-expense-id]');
        if (!row) return;
        const expense = expenses.find(e => String(e.id) === row.dataset.expenseId);
        if (!expense) return;
        if (event.target.closest('[data-edit]')) openExpense(expense);
        if (event.target.closest('[data-delete]')) {
            deleteForm.elements.expense_id.value = expense.id;
            $('delete-description').textContent = expense.description;
            $('delete-error').textContent = '';
            $('delete-dialog').showModal();
        }
    });

    deleteForm.addEventListener('submit', event => {
        event.preventDefault();
        withBusy(deleteForm, async () => {
            try {
                await API.deleteExpense(deleteForm.elements.expense_id.value);
                $('delete-dialog').close();
                toast('Expense deleted.');
                await load();
            } catch (error) {
                $('delete-error').textContent = error.message;
            }
        });
    });

    $('expense-search').addEventListener('input', () => { if (group) renderExpenses(); });
    $('group-retry').addEventListener('click', load);
    $('expense-state').querySelector('[data-retry]').addEventListener('click', load);
    load();
})();
