(function () {
    if (document.body.dataset.page !== 'account' || !window.Auth) return;

    function setup(formId, errorId, send) {
        const form = document.getElementById(formId);
        form.addEventListener('submit', event => {
            event.preventDefault();
            if (!form.reportValidity()) return;
            const feedback = document.getElementById(errorId);
            feedback.textContent = '';
            UI.withBusy(form, async () => {
                try {
                    await send(new FormData(form), form);
                } catch (error) {
                    feedback.textContent = error.message;
                }
            });
        });
    }

    setup('password-form', 'password-error', async (data, form) => {
        await API.changePassword(data.get('current_password'), data.get('new_password'));
        form.reset();
        UI.toast('Password changed. Other sessions were signed out.');
    });

    setup('code-form', 'code-error', async (data, form) => {
        const result = await API.newRecoveryCode(data.get('password'));
        form.reset();
        document.getElementById('recovery-code').textContent = result.recovery_code;
        document.getElementById('code-result').hidden = false;
    });

    Auth.get().catch(error => UI.toast(error.message, true));
})();
