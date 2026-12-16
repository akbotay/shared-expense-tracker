(function () {
    const TOKEN_KEY = 'expense_tracker_token';
    const Token = {
        get() {
            try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
        },
        set(value) {
            try { localStorage.setItem(TOKEN_KEY, value); } catch {  }
        },
        clear() {
            try { localStorage.removeItem(TOKEN_KEY); } catch {  }
        },
    };

    class ApiError extends Error {
        constructor(status, message) {
            super(message);
            this.status = status;
        }
    }
    function readableDetail(detail) {
        if (typeof detail === 'string') return detail;
        if (Array.isArray(detail) && detail.length) {
            return detail.map(item => {
                const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : '';
                const text = String(item.msg || 'Invalid value').replace(/^Value error, /, '');
                return field && field !== 'body' ? `${field}: ${text}` : text;
            }).join('. ');
        }
        return '';
    }

    const FALLBACK_MESSAGES = {
        400: 'The request was not valid.',
        401: 'Your session has expired. Please sign in again.',
        403: 'You do not have permission to do this.',
        404: 'The requested item was not found.',
        409: 'This conflicts with existing data.',
        422: 'Please check the entered values.',
    };

    async function request(method, path, body, { auth = true } = {}) {
        const headers = { Accept: 'application/json' };
        if (body !== undefined) headers['Content-Type'] = 'application/json';
        if (auth && Token.get()) headers.Authorization = 'Bearer ' + Token.get();

        let response;
        try {
            response = await fetch(window.APP_CONFIG.API_BASE_URL + path, {
                method,
                headers,
                body: body === undefined ? undefined : JSON.stringify(body),
            });
        } catch {
            throw new ApiError(0, 'Cannot reach the server. Check your connection and that the backend is running.');
        }

        if (response.status === 204) return null;

        let data = null;
        try { data = await response.json(); } catch {  }

        if (!response.ok) {
            const message = (response.status >= 500 ? '' : readableDetail(data && data.detail))
                || FALLBACK_MESSAGES[response.status]
                || (response.status >= 500 ? 'Something went wrong on the server. Please try again later.' : 'The request failed.');
            if (response.status === 401 && auth) {
                Token.clear();
                if (!document.body.matches('[data-page="login"], [data-page="register"]')) {
                    window.location.replace('login.html?expired=1');
                }
            }
            throw new ApiError(response.status, message);
        }
        return data;
    }

    const API = {
        register: (name, email, password) => request('POST', '/auth/register', { name, email, password }, { auth: false }),
        login: async (email, password) => {
            const data = await request('POST', '/auth/login', { email, password }, { auth: false });
            Token.set(data.access_token);
        },
        me: () => request('GET', '/users/me'),
        resetPassword: (email, recoveryCode, newPassword) => request('POST', '/auth/reset-password', { email, recovery_code: recoveryCode, new_password: newPassword }, { auth: false }),
        newRecoveryCode: password => request('POST', '/users/me/recovery-code', { password }),
        changePassword: async (currentPassword, newPassword) => {
            const data = await request('PUT', '/users/me/password', { current_password: currentPassword, new_password: newPassword });
            Token.set(data.access_token);
        },
        listGroups: () => request('GET', '/groups'),
        createGroup: name => request('POST', '/groups', { name }),
        joinGroup: joinCode => request('POST', '/groups/join', { join_code: joinCode }),
        getGroup: id => request('GET', '/groups/' + encodeURIComponent(id)),
        listExpenses: id => request('GET', '/groups/' + encodeURIComponent(id) + '/expenses'),
        createExpense: (id, expense) => request('POST', '/groups/' + encodeURIComponent(id) + '/expenses', expense),
        updateExpense: (id, expense) => request('PUT', '/expenses/' + encodeURIComponent(id), expense),
        deleteExpense: id => request('DELETE', '/expenses/' + encodeURIComponent(id)),
    };

    window.Token = Token;
    window.ApiError = ApiError;
    window.API = API;
})();
