
document.addEventListener("DOMContentLoaded", () => {
    // Main elements
    const card = document.getElementById("authCard");

    const loginBox = document.querySelector(".form-box.login");
    const registerBox = document.querySelector(".form-box.register");

    const loginInfo = document.querySelector(".info-content.login");
    const registerInfo = document.querySelector(".info-content.register");

    const toRegister = document.getElementById("toRegister");
    const toLogin = document.getElementById("toLogin");

    const loginForm = document.getElementById("loginForm");
    const registerForm = document.getElementById("registerForm");

    const toast = document.getElementById("toast");
    const toastText = document.getElementById("toastText");

    if (!card || !loginForm || !registerForm) {
        console.error("LearnLoop authentication elements were not found.");
        return;
    }

    // Switch between Login and Register
    function setAuthMode(isRegister) {
        card.classList.toggle("active", isRegister);

        if (loginBox) {
            loginBox.inert = isRegister;
            loginBox.setAttribute("aria-hidden", String(isRegister));
        }

        if (registerBox) {
            registerBox.inert = !isRegister;
            registerBox.setAttribute("aria-hidden", String(!isRegister));
        }

        if (loginInfo) {
            loginInfo.setAttribute("aria-hidden", String(isRegister));
        }

        if (registerInfo) {
            registerInfo.setAttribute("aria-hidden", String(!isRegister));
        }
    }

    if (toRegister) {
        toRegister.addEventListener("click", (event) => {
            event.preventDefault();
            setAuthMode(true);
        });
    }

    if (toLogin) {
        toLogin.addEventListener("click", (event) => {
            event.preventDefault();
            setAuthMode(false);
        });
    }

    // Show or hide passwords
    document.querySelectorAll(".toggle-pw").forEach(button => {
        button.addEventListener("click", () => {
            const targetId = button.dataset.target;
            const passwordInput = document.getElementById(targetId);

            if (!passwordInput) return;

            const isPassword = passwordInput.type === "password";
            passwordInput.type = isPassword ? "text" : "password";

            button.setAttribute(
                "aria-label",
                isPassword ? "Hide password" : "Show password"
            );
        });
    });

    // Toast notification
    function showToast(message) {
        if (!toast || !toastText) {
            alert(message);
            return;
        }

        toastText.textContent = message;
        toast.classList.add("show");

        clearTimeout(window.learnLoopToastTimer);

        window.learnLoopToastTimer = setTimeout(() => {
            toast.classList.remove("show");
        }, 3000);
    }

    // Connect frontend to Flask
    async function authenticate(url, payload, form, loadingText) {
        const submitButton = form.querySelector('button[type="submit"]');
        const originalText = submitButton?.textContent;

        try {
            if (submitButton) {
                submitButton.disabled = true;
                submitButton.textContent = loadingText;
            }

            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (!response.ok) {
                showToast(data.error || "Authentication failed.");
                return;
            }

            showToast(data.message || "Success!");

            // Redirect after successful authentication
            window.location.href = data.redirect || "/dashboard";

        } catch (error) {
            console.error("Authentication error:", error);
            showToast("Unable to connect to LearnLoop. Check your server.");
        } finally {
            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = originalText;
            }
        }
    }

    // LOGIN
    loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const username = document
            .getElementById("loginUsername")
            ?.value.trim();

        const password = document
            .getElementById("loginPassword")
            ?.value;

        if (!username || !password) {
            showToast("Please enter your username and password.");
            return;
        }

        await authenticate(
            "/login",
            { username, password },
            loginForm,
            "Signing in..."
        );
    });

    // REGISTER
    registerForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const username = document
            .getElementById("regUsername")
            ?.value.trim();

        const email = document
            .getElementById("regEmail")
            ?.value.trim();

        const password = document
            .getElementById("regPassword")
            ?.value;

        if (!username || !email || !password) {
            showToast("Please complete all registration fields.");
            return;
        }

        if (username.length < 3) {
            showToast("Username must contain at least 3 characters.");
            return;
        }

        if (password.length < 8) {
            showToast("Password must contain at least 8 characters.");
            return;
        }

        await authenticate(
            "/register",
            { username, email, password },
            registerForm,
            "Creating account..."
        );
    });

    // Start with Login visible
    setAuthMode(false);

    console.log("LearnLoop authentication connected to Flask.");
});
