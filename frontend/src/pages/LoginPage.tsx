import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "@/auth/AuthContext";
import { extractApiError } from "@/api/client";
import { useLocale } from "@/i18n/LocaleContext";

export function LoginPage() {
    const { login } = useAuth();
    const { language, setLanguage, t } = useLocale();
    const navigate = useNavigate();
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState<string | null>(null);
    const [busy, setBusy] = useState(false);

    async function onSubmit(e: FormEvent) {
        e.preventDefault();
        setBusy(true);
        setError(null);
        try {
            await login(email, password);
            navigate("/", { replace: true });
        } catch (err) {
            const apiError = extractApiError(err);
            setError(
                apiError.code === "LOGIN_RATE_LIMITED"
                    ? t(
                          "محاولات كثيرة، الرجاء الانتظار قليلاً قبل إعادة المحاولة.",
                      )
                    : t("البريد الإلكتروني أو كلمة المرور غير صحيحة."),
            );
        } finally {
            setBusy(false);
        }
    }

    return (
        <div className="auth-screen">
            <button
                className="language-toggle auth-screen__language-toggle"
                type="button"
                onClick={() => setLanguage(language === "ar" ? "en" : "ar")}
                aria-label={
                    language === "ar"
                        ? "Switch to English"
                        : "التبديل إلى العربية"
                }
            >
                {language === "ar" ? "English" : "العربية"}
            </button>
            <div className="auth-screen__panel">
                <div className="auth-screen__brand">
                    <div className="sidebar__brand-mark">ر</div>
                    <h1>{t("نظام سمارت سكول لإدارة المدرسة")}</h1>
                    <p>
                        {t(
                            "منصة موحّدة لمعهد رشد التعليمي تربط الإدارة والمعلمين بسجل الطلاب، الحضور، الدرجات والجدول الدراسي — تعمل بالكامل على شبكة المدرسة المحلية دون الحاجة لإنترنت خارجي.",
                        )}
                    </p>
                </div>
            </div>
            <div className="auth-screen__panel">
                <div className="auth-card">
                    <h2>{t("تسجيل الدخول")}</h2>
                    <p className="sub">
                        {t("أدخل بيانات حسابك الوظيفي للمتابعة")}
                    </p>

                    {error && (
                        <div className="banner banner--danger">{error}</div>
                    )}

                    <form onSubmit={onSubmit}>
                        <div className="field">
                            <label htmlFor="email">
                                {t("البريد الإلكتروني")}
                            </label>
                            <input
                                id="email"
                                className="input"
                                type="email"
                                autoComplete="username"
                                required
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                placeholder="name@rushd.edu"
                            />
                        </div>
                        <div className="field">
                            <label htmlFor="password">{t("كلمة المرور")}</label>
                            <input
                                id="password"
                                className="input"
                                type="password"
                                autoComplete="current-password"
                                required
                                minLength={8}
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                placeholder="••••••••"
                            />
                        </div>
                        <button
                            className="btn btn--primary"
                            type="submit"
                            disabled={busy}
                        >
                            {busy ? t("جارٍ الدخول...") : t("دخول")}
                        </button>
                    </form>
                </div>
            </div>
        </div>
    );
}
