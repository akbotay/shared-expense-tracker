(function () {
    const form = document.getElementById('reset-form');

    form.addEventListener('submit', event => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        const feedback = document.getElementById('reset-error');
        feedback.textContent = '';
        const data = new FormData(form);
        UI.withBusy(form, async () => {
            try {
                const result = await API.resetPassword(data.get('email').trim(), data.get('recovery_code').trim(), data.get('password'));
                Token.clear();
                form.hidden = true;
                form.reset();
                document.getElementById('recovery-code').textContent = result.recovery_code;
                document.getElementById('reset-done').hidden = false;
            } catch (error) {
                feedback.textContent = error.message;
            }
        });
    });
})();
