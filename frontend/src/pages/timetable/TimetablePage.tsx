import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { extractApiError } from "@/api/client";
import {
    AcademicYearsApi,
    ClassesApi,
    ClassSubjectsApi,
    DaysApi,
    SessionsApi,
    TimetableApi,
} from "@/api/endpoints";
import type {
    ClassSubject,
    SchoolClass,
    SchoolDay,
    Session,
    TimetableConflict,
    TimetableEntry,
    WeekDay,
} from "@/api/types";
import { useAuth } from "@/auth/AuthContext";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { Drawer } from "@/components/ui/Drawer";
import { Field } from "@/components/ui/Field";
import { PageHeader } from "@/components/ui/PageHeader";
import { SearchSelect, type SearchOption } from "@/components/ui/SearchSelect";
import { useToast } from "@/components/ui/Toast";
import { Icon } from "@/icons/Icon";
import { fetchAllPages } from "@/lib/fetchAll";
import { formatTime, weekdayLabel } from "@/lib/format";
import { loadClassOptions } from "@/lib/pickers";
import { useDirectory } from "@/lib/useDirectory";
import { getActiveLanguage, localize } from "@/i18n/LocaleContext";

type Tab = "grid" | "sessions";

type PendingTimetableChange =
        | {
                    kind: "create";
                    tempId: number;
                    session_id: number;
                    class_subject_id: number;
            }
        | {
                    kind: "update";
                    timetable_id: number;
                    session_id: number;
                    class_subject_id: number;
            }
        | { kind: "delete"; timetable_id: number };

const WEEK_ORDER: WeekDay[] = [
    "SUNDAY",
    "MONDAY",
    "TUESDAY",
    "WEDNESDAY",
    "THURSDAY",
    "FRIDAY",
    "SATURDAY",
];
const EMPTY_TIMETABLE_ENTRIES: TimetableEntry[] = [];

export function TimetablePage() {
    const [tab, setTab] = useState<Tab>("grid");

    return (
        <div>
            <PageHeader
                title="الجدول الدراسي"
                subtitle="بناء الجدول الأسبوعي وتوليده تلقائياً مع كشف التعارضات"
            />

            <div className="tabs">
                <button
                    className={`tab${tab === "grid" ? " active" : ""}`}
                    onClick={() => setTab("grid")}
                >
                    الجدول الأسبوعي
                </button>
                <button
                    className={`tab${tab === "sessions" ? " active" : ""}`}
                    onClick={() => setTab("sessions")}
                >
                    الأيام والحصص
                </button>
            </div>

            {tab === "grid" && <GridTab />}
            {tab === "sessions" && <SessionsTab />}
        </div>
    );
}

const GENERATE_ERROR_LABELS: Record<string, string> = {
    CURRENT_ACADEMIC_YEAR_NOT_FOUND: "لا يوجد عام دراسي بعد.",
};

const ENTRY_ERROR_LABELS: Record<string, string> = {
    TIMETABLE_SLOT_CONFLICT:
        "هذا الفصل أو هذا المعلم لديه حصة أخرى مجدولة بالفعل في نفس الموعد.",
    TEACHER_UNAVAILABLE:
        "المعلم المسؤول عن هذه المادة غير متاح للتدريس في هذا الموعد — يمكن تعديل أوقات توفّره من صفحة المعلمين.",
    SUBJECT_SESSION_COUNT_EXCEEDED:
        "وصلت المادة إلى العدد المطلوب من الحصص.",
    SUBJECT_SESSION_COUNT_BELOW_REQUIRED:
        "لا يمكن حذف الحصة؛ يجب أن تحتفظ المادة بالعدد المطلوب من الحصص.",
};

function GridTab() {
    const { can, isAdmin } = useAuth();
    const { push } = useToast();
    const queryClient = useQueryClient();
    const { className, subjectName, teacherName } = useDirectory();
    const [generationConflicts, setGenerationConflicts] = useState<
        string[] | null
    >(null);
    const [commitConflicts, setCommitConflicts] = useState<
        TimetableConflict[] | null
    >(null);
    const [classFilter, setClassFilter] = useState<SearchOption | null>(null);
    const [selectedTimetableIds, setSelectedTimetableIds] = useState<number[]>(
        [],
    );
    const [draftSessions, setDraftSessions] = useState<Record<number, number>>(
        {},
    );
    const [pendingChanges, setPendingChanges] = useState<
        PendingTimetableChange[]
    >([]);
    const [toAdd, setToAdd] = useState<Session | null>(null);
    const [toEdit, setToEdit] = useState<TimetableEntry | null>(null);
    const [toRemove, setToRemove] = useState<TimetableEntry | null>(null);
    const canManage = isAdmin || can("timetable.manage");

    const daysQuery = useQuery({
        queryKey: ["days"],
        queryFn: () => DaysApi.list(),
        refetchOnMount: "always",
    });
    const sessionsQuery = useQuery({
        queryKey: ["sessions"],
        queryFn: () => SessionsApi.list({ page_size: 100 }),
        refetchOnMount: "always",
    });
    const timetableQuery = useQuery({
        queryKey: ["timetable", classFilter?.value ?? null],
        queryFn: () =>
            fetchAllPages((page, page_size) =>
                TimetableApi.list({
                    page,
                    page_size,
                    class_id: classFilter?.value,
                }),
            ),
        refetchOnMount: "always",
    });
    const validationQuery = useQuery({
        queryKey: ["timetable-validation"],
        queryFn: () => TimetableApi.validate(),
        enabled: canManage,
    });
    const exportTimetableQuery = useQuery({
        queryKey: ["timetable-export"],
        queryFn: () =>
            fetchAllPages((page, page_size) =>
                TimetableApi.list({ page, page_size }),
            ),
    });
    const classSubjectsQuery = useQuery({
        queryKey: ["class-subjects-all"],
        queryFn: () =>
            fetchAllPages((page, page_size) =>
                ClassSubjectsApi.list({ page, page_size }),
            ),
    });
    const exportClassesQuery = useQuery({
        queryKey: ["timetable-export-classes"],
        queryFn: async () => {
            const years = await AcademicYearsApi.list({
                page: 1,
                page_size: 1,
            });
            const academicYear = years.items[0];
            if (!academicYear) return { academicYear: null, classes: [] };
            const classes = await fetchAllPages((page, page_size) =>
                ClassesApi.list({
                    page,
                    page_size,
                    academic_year_id: academicYear.academic_year_id,
                }),
            );
            return { academicYear, classes };
        },
    });

    const generateMutation = useMutation({
        mutationFn: (commit: boolean) => TimetableApi.generate({ commit }),
        onSuccess: (result, commit) => {
            setGenerationConflicts(result.conflicts);
            if (commit && result.valid) {
                push("تم توليد الجدول الدراسي واعتماده", "success");
                queryClient.invalidateQueries({ queryKey: ["timetable"] });
                queryClient.invalidateQueries({
                    queryKey: ["timetable-validation"],
                });
            } else if (result.valid) {
                push("لا توجد تعارضات — يمكنك الاعتماد الآن", "success");
            } else {
                push(
                    "تم اكتشاف تعارضات في الجدول، راجع القائمة أدناه",
                    "danger",
                );
            }
        },
        onError: (err) => {
            const apiError = extractApiError(err);
            push(
                (apiError.code && GENERATE_ERROR_LABELS[apiError.code]) ||
                    apiError.message,
                "danger",
            );
        },
    });

    const handleEntryError = (err: unknown) => {
        const apiError = extractApiError(err);
        push(
            (apiError.code && ENTRY_ERROR_LABELS[apiError.code]) ||
                apiError.message,
            "danger",
        );
    };
    const saveMutation = useMutation({
        mutationFn: async () => {
            const updates = new Map<number, { session_id: number; class_subject_id: number }>();
            const creates: { session_id: number; class_subject_id: number }[] = [];
            const deletes: number[] = [];

            for (const change of pendingChanges) {
                if (change.kind === "create") {
                    creates.push({ session_id: change.session_id, class_subject_id: change.class_subject_id });
                } else if (change.kind === "update") {
                    updates.set(change.timetable_id, {
                        session_id: change.session_id,
                        class_subject_id: change.class_subject_id,
                    });
                } else {
                    deletes.push(change.timetable_id);
                }
            }

            for (const entry of timetableEntries) {
                if (deletes.includes(entry.timetable_id)) continue;
                const sessionId = draftSessions[entry.timetable_id];
                if (sessionId !== undefined) {
                    const draftEntry = draftEntries.find(
                        (candidate) => candidate.timetable_id === entry.timetable_id,
                    );
                    updates.set(entry.timetable_id, {
                        session_id: sessionId,
                        class_subject_id: draftEntry?.class_subject_id ?? entry.class_subject_id,
                    });
                }
            }

            for (const update of updates) await TimetableApi.update(update[0], update[1]);
            for (const create of creates) await TimetableApi.create(create);
            for (const id of deletes) await TimetableApi.remove(id);
        },
        onSuccess: () => {
            setSelectedTimetableIds([]);
            setDraftSessions({});
            setPendingChanges([]);
            setCommitConflicts(null);
            queryClient.invalidateQueries({ queryKey: ["timetable"] });
            queryClient.invalidateQueries({ queryKey: ["timetable-validation"] });
            push("تم حفظ تعديلات الجدول الدراسي", "success");
        },
        onError: (err) => handleEntryError(err),
    });

    const days = daysQuery.data ?? [];
    const sessions = sessionsQuery.data?.items ?? [];
    const sortedDays = [...days].sort(
        (a, b) => WEEK_ORDER.indexOf(a.day) - WEEK_ORDER.indexOf(b.day),
    );

    const timeSlots = useMemo(() => {
        const uniq = Array.from(
            new Set(sessions.map((s) => `${s.start_time}-${s.end_time}`)),
        );
        return uniq.sort();
    }, [sessions]);

    const classSubjectLabel = (id: number) => {
        const cs = classSubjectsQuery.data?.find(
            (x) => x.class_subject_id === id,
        );
        if (!cs) return `#${id}`;
        return `${className(cs.class_id)} · ${subjectName(cs.subject_id)}`;
    };

    const timetableEntries = timetableQuery.data ?? EMPTY_TIMETABLE_ENTRIES;
    const draftEntries = useMemo(() => {
        const deletedIds = new Set(
            pendingChanges
                .filter((change) => change.kind === "delete")
                .map((change) => change.timetable_id),
        );
        const updates = new Map(
            pendingChanges
                .filter((change) => change.kind === "update")
                .map((change) => [change.timetable_id, change]),
        );
        const existingEntries = timetableEntries
            .filter((entry) => !deletedIds.has(entry.timetable_id))
            .map((entry) => {
                const update = updates.get(entry.timetable_id);
                return {
                    ...entry,
                    session_id:
                        draftSessions[entry.timetable_id] ??
                        update?.session_id ??
                        entry.session_id,
                    class_subject_id:
                        update?.class_subject_id ?? entry.class_subject_id,
                };
            });
        const createdEntries = pendingChanges
            .filter((change): change is Extract<PendingTimetableChange, { kind: "create" }> => change.kind === "create")
            .map((change) => ({
                timetable_id: change.tempId,
                session_id: change.session_id,
                class_subject_id: change.class_subject_id,
            }));
        return [...existingEntries, ...createdEntries];
    }, [draftSessions, pendingChanges, timetableEntries]);
    const entryById = useMemo(
        () => new Map(draftEntries.map((entry) => [entry.timetable_id, entry])),
        [draftEntries],
    );
    const hasPendingChanges = draftSessions && Object.keys(draftSessions).length > 0 || pendingChanges.length > 0;
    const persistedConflicts = validationQuery.data?.conflicts ?? [];
    const entryMutationPending = saveMutation.isPending;

    function queueUpdate(data: { id: number; session_id: number; class_subject_id: number }) {
        setPendingChanges((current) => [
            ...current.filter((change) => !(change.kind === "update" && change.timetable_id === data.id)),
            { kind: "update", timetable_id: data.id, session_id: data.session_id, class_subject_id: data.class_subject_id },
        ]);
        setToEdit(null);
        setCommitConflicts(null);
    }

    function queueCreate(data: { session_id: number; class_subject_id: number }) {
        setPendingChanges((current) => [
            ...current,
            { kind: "create", tempId: -Date.now() - current.length, ...data },
        ]);
        setToAdd(null);
        setCommitConflicts(null);
    }

    function queueDelete(id: number) {
        setPendingChanges((current) => {
            const create = current.find((change) => change.kind === "create" && change.tempId === id);
            if (create) return current.filter((change) => change !== create);
            return [
                ...current.filter((change) => !(change.kind === "update" && change.timetable_id === id)),
                { kind: "delete", timetable_id: id },
            ];
        });
        setToRemove(null);
        setCommitConflicts(null);
    }

    function selectForSwap(timetableId: number) {
        if (selectedTimetableIds.includes(timetableId)) {
            setSelectedTimetableIds(
                selectedTimetableIds.filter((id) => id !== timetableId),
            );
            return;
        }
        if (selectedTimetableIds.length === 0) {
            setSelectedTimetableIds([timetableId]);
            return;
        }
        const first = entryById.get(selectedTimetableIds[0]!);
        const next = entryById.get(timetableId);
        if (first?.class_subject_id === next?.class_subject_id) {
            push("اختر مادتين مختلفتين للتبديل", "danger");
            return;
        }
        if (first?.session_id === next?.session_id) {
            push("اختر حصتين من جلستين مختلفتين للتبديل", "danger");
            return;
        }
        setSelectedTimetableIds([selectedTimetableIds[0]!, timetableId]);
    }

    function stageSelectedSwap() {
        const [firstId, secondId] = selectedTimetableIds;
        const first = entryById.get(firstId!);
        const second = entryById.get(secondId!);
        if (!first || !second) return;
        setDraftSessions((current) => ({
            ...current,
            [first.timetable_id]: second.session_id,
            [second.timetable_id]: first.session_id,
        }));
        setSelectedTimetableIds([]);
        setCommitConflicts(null);
        push("تم تبديل الحصتين كمشروع تعديل غير محفوظ", "success");
    }

    function describeConflict(conflict: TimetableConflict) {
        const subjects = conflict.class_subject_ids
            .map(classSubjectLabel)
            .join("، ");
        const teachers = conflict.teacher_ids.map(teacherName).join("، ");
        const session = sessions.find(
            (item) => item.session_id === conflict.session_id,
        );
        const sessionLabel = session
            ? `${formatTime(session.start_time)}–${formatTime(session.end_time)}`
            : `#${conflict.session_id}`;
        const typeLabels = {
            CLASS_SESSION_CONFLICT: "تعارض فصل",
            TEACHER_SESSION_CONFLICT: "تعارض معلم",
            TEACHER_UNAVAILABLE: "المعلم غير متاح",
            DUPLICATE_CLASS_SUBJECT_SESSION: "تكرار مادة في الحصة",
        } as const;
        return localize(
            "{{type}} في الحصة {{session}} — المواد: {{subjects}} — المعلمون: {{teachers}}",
            undefined,
            {
                type: localize(typeLabels[conflict.conflict_type]),
                session: sessionLabel,
                subjects,
                teachers,
            },
        );
    }

    const isLoading =
        daysQuery.isLoading ||
        sessionsQuery.isLoading ||
        timetableQuery.isLoading;

    function exportPdf() {
        const exportData = exportClassesQuery.data;
        if (!exportData?.academicYear || exportData.classes.length === 0) {
            push(
                "لا توجد فصول دراسية في العام الأكاديمي الحالي لتصديرها.",
                "danger",
            );
            return;
        }
        const exportEntries = exportTimetableQuery.data ?? [];
        if (exportEntries.length === 0) {
            push("لا توجد بيانات جدول جاهزة للتصدير.", "danger");
            return;
        }
        const opened = openTimetablePrintView({
            academicYearName: exportData.academicYear.name,
            days: sortedDays,
            sessions,
            classes: exportData.classes,
            entries: exportEntries,
            classSubjects: classSubjectsQuery.data ?? [],
            subjectName,
            teacherName,
        });
        if (!opened) {
            push(
                "تعذر فتح نافذة التصدير. اسمح بالنوافذ المنبثقة ثم حاول مجدداً.",
                "danger",
            );
            return;
        }
        push(
            "ستفتح نافذة الطباعة؛ اختر «حفظ بصيغة PDF» لإتمام التصدير.",
            "success",
        );
    }

    return (
        <div>
            <div
                style={{
                    display: "flex",
                    gap: 8,
                    alignItems: "center",
                    marginBottom: 16,
                }}
            >
                <div style={{ width: 220 }}>
                    <SearchSelect
                        value={classFilter}
                        onChange={(value) => {
                            setClassFilter(value);
                            setSelectedTimetableIds([]);
                        }}
                        loadOptions={loadClassOptions}
                        placeholder="تصفية حسب الفصل"
                    />
                </div>
                {classFilter && (
                    <button
                        className="btn btn--ghost btn--sm"
                        onClick={() => setClassFilter(null)}
                    >
                        كل الفصول
                    </button>
                )}
                <button
                    className="btn btn--secondary btn--sm"
                    onClick={exportPdf}
                    disabled={
                        isLoading ||
                        exportClassesQuery.isLoading ||
                        exportTimetableQuery.isLoading ||
                        hasPendingChanges
                    }
                    title={
                            hasPendingChanges
                            ? "احفظ التعديلات اليدوية قبل التصدير"
                            : undefined
                    }
                >
                    <Icon name="download" width={14} height={14} />
                    تصدير PDF
                </button>
            </div>

            {canManage && (
                <div className="card" style={{ marginBottom: 16 }}>
                    <div
                        className="card__body"
                        style={{
                            display: "flex",
                            gap: 10,
                            alignItems: "center",
                            flexWrap: "wrap",
                        }}
                    >
                        <button
                            className="btn btn--secondary btn--sm"
                            onClick={() => generateMutation.mutate(false)}
                            disabled={generateMutation.isPending}
                        >
                            <Icon name="calendar" width={14} height={14} />
                            معاينة توليد الجدول
                        </button>
                        <button
                            className="btn btn--primary btn--sm"
                            onClick={() => generateMutation.mutate(true)}
                            disabled={generateMutation.isPending}
                        >
                            <Icon name="check" width={14} height={14} />
                            توليد واعتماد الجدول
                        </button>
                        {generationConflicts &&
                            generationConflicts.length > 0 && (
                                <span className="badge badge--danger">
                                    {generationConflicts.length} تعارض
                                </span>
                            )}
                    </div>
                    {generationConflicts && generationConflicts.length > 0 && (
                        <div className="card__body" style={{ paddingTop: 0 }}>
                            <div
                                className="banner banner--danger"
                                style={{
                                    flexDirection: "column",
                                    alignItems: "stretch",
                                    gap: 4,
                                }}
                            >
                                {generationConflicts.map((c, i) => (
                                    <span key={i}>{c}</span>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            )}

            {canManage && timetableEntries.length > 0 && (
                <div className="banner banner--info timetable-swap-panel">
                    <div>
                        <strong>تعديل يدوي للجدول</strong>
                        <div className="muted">
                            {selectedTimetableIds.length === 0 &&
                                "اختر مادة من حصة، ثم مادة من حصة مختلفة."}
                            {selectedTimetableIds.length === 1 &&
                                "اختر المادة الثانية التي تريد تبديلها معها."}
                            {selectedTimetableIds.length === 2 &&
                                "أصبح التبديل جاهزاً — أضفه كتعديل مؤقت."}
                        </div>
                    </div>
                    <button
                        className="btn btn--secondary btn--sm"
                        disabled={
                            selectedTimetableIds.length !== 2 ||
                            saveMutation.isPending
                        }
                        onClick={stageSelectedSwap}
                    >
                        <Icon name="edit" width={14} height={14} />
                        تبديل الحصتين المحددتين
                    </button>
                </div>
            )}

            {persistedConflicts.length > 0 && (
                <div
                    className="banner banner--danger"
                    style={{
                        flexDirection: "column",
                        alignItems: "stretch",
                        gap: 4,
                        marginBottom: 16,
                    }}
                >
                    <strong>يوجد تعارض في الجدول الحالي يجب حله:</strong>
                    {persistedConflicts.map((conflict, index) => (
                        <span
                            key={`${conflict.conflict_type}-${conflict.session_id}-${index}`}
                        >
                            {describeConflict(conflict)}
                        </span>
                    ))}
                </div>
            )}

            {canManage && hasPendingChanges && (
                <div className="banner banner--warning timetable-swap-panel">
                    <div>
                        <strong>تعديلات يدوية غير محفوظة</strong>
                        <div className="muted">
                            يمكنك الاستمرار في التبديل حتى لو ظهرت تعارضات. لن
                            يتم حفظ الجدول قبل حلها.
                        </div>
                    </div>
                    <div
                        style={{
                            display: "flex",
                            gap: 8,
                            alignItems: "center",
                            flexWrap: "wrap",
                        }}
                    >
                        <button
                            className="btn btn--ghost btn--sm"
                            disabled={saveMutation.isPending}
                            onClick={() => {
                                setDraftSessions({});
                                setPendingChanges([]);
                                setCommitConflicts(null);
                            }}
                        >
                            إلغاء التعديلات
                        </button>
                        <button
                            className="btn btn--primary btn--sm"
                            disabled={saveMutation.isPending}
                            onClick={() => saveMutation.mutate()}
                        >
                            <Icon name="check" width={14} height={14} />
                            {saveMutation.isPending
                                ? "جارٍ التحقق والحفظ..."
                                : "حفظ التعديلات"}
                        </button>
                    </div>
                </div>
            )}

            {commitConflicts && commitConflicts.length > 0 && (
                <div
                    className="banner banner--danger"
                    style={{
                        flexDirection: "column",
                        alignItems: "stretch",
                        gap: 4,
                        marginBottom: 16,
                    }}
                >
                    <strong>تعذر حفظ الجدول بسبب التعارضات التالية:</strong>
                    {commitConflicts.map((conflict, index) => (
                        <span
                            key={`${conflict.conflict_type}-${conflict.session_id}-${index}`}
                        >
                            {describeConflict(conflict)}
                        </span>
                    ))}
                </div>
            )}

            {isLoading && (
                <div className="loading-row">
                    <span className="spinner" />
                </div>
            )}

            {!isLoading && sortedDays.length === 0 && (
                <div className="empty-state">
                    <Icon name="timetable" />
                    <strong>لم يتم إعداد أيام وحصص دراسية بعد</strong>
                    <span>ابدأ من تبويب «الأيام والحصص»</span>
                </div>
            )}

            {!isLoading && sortedDays.length > 0 && (
                <div className="table-wrap">
                    <table className="data-table">
                        <thead>
                            <tr>
                                <th>الحصة</th>
                                {sortedDays.map((d) => (
                                    <th key={d.day_id}>
                                        {weekdayLabel(d.day)}
                                    </th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {timeSlots.map((slot) => {
                                const [start] = slot.split("-");
                                return (
                                    <tr key={slot}>
                                        <td className="mono-num">
                                            {formatTime(start)}
                                        </td>
                                        {sortedDays.map((d) => {
                                            const session = sessions.find(
                                                (s) =>
                                                    s.day_id === d.day_id &&
                                                    `${s.start_time}-${s.end_time}` ===
                                                        slot,
                                            );
                                            const entries = session
                                                ? draftEntries.filter(
                                                      (t) =>
                                                          t.session_id ===
                                                          session.session_id,
                                                  )
                                                : [];
                                            return (
                                                <td key={d.day_id}>
                                                    {entries.length === 0 && (
                                                        <span className="muted">
                                                            —
                                                        </span>
                                                    )}
                                                    {entries.map((e) => (
                                                        <div
                                                            key={e.timetable_id}
                                                            style={{
                                                                display: "flex",
                                                                alignItems:
                                                                    "center",
                                                                gap: 2,
                                                                marginBottom: 4,
                                                            }}
                                                        >
                                                            <button
                                                                type="button"
                                                                className={`badge badge--info timetable-entry-button${selectedTimetableIds.includes(e.timetable_id) ? " selected" : ""}`}
                                                                disabled={
                                                                    !canManage ||
                                                                    saveMutation.isPending ||
                                                                    e.timetable_id < 0 ||
                                                                    entryMutationPending
                                                                }
                                                                onClick={() =>
                                                                    selectForSwap(
                                                                        e.timetable_id,
                                                                    )
                                                                }
                                                                aria-pressed={selectedTimetableIds.includes(
                                                                    e.timetable_id,
                                                                )}
                                                                title={
                                                                    canManage
                                                                        ? "انقر لاختيار هذه الحصة للتبديل"
                                                                        : undefined
                                                                }
                                                            >
                                                                {classSubjectLabel(
                                                                    e.class_subject_id,
                                                                )}
                                                            </button>
                                                            {canManage && (
                                                                <>
                                                                    <button
                                                                        className="icon-btn"
                                                                        title="تعديل الحصة"
                                                                        disabled={
                                                                            entryMutationPending
                                                                        }
                                                                        onClick={() =>
                                                                            setToEdit(
                                                                                e,
                                                                            )
                                                                        }
                                                                    >
                                                                        <Icon
                                                                            name="edit"
                                                                            width={
                                                                                12
                                                                            }
                                                                            height={
                                                                                12
                                                                            }
                                                                        />
                                                                    </button>
                                                                    <button
                                                                        className="icon-btn"
                                                                        title="حذف الحصة"
                                                                        disabled={
                                                                            entryMutationPending
                                                                        }
                                                                        onClick={() =>
                                                                            setToRemove(
                                                                                e,
                                                                            )
                                                                        }
                                                                    >
                                                                        <Icon
                                                                            name="trash"
                                                                            width={
                                                                                12
                                                                            }
                                                                            height={
                                                                                12
                                                                            }
                                                                            className="text-danger"
                                                                        />
                                                                    </button>
                                                                </>
                                                            )}
                                                        </div>
                                                    ))}
                                                    {canManage && session && (
                                                        <button
                                                            className="icon-btn"
                                                            title="إضافة حصة هنا"
                                                            disabled={
                                                                entryMutationPending
                                                            }
                                                            onClick={() =>
                                                                setToAdd(
                                                                    session,
                                                                )
                                                            }
                                                        >
                                                            <Icon
                                                                name="plus"
                                                                width={12}
                                                                height={12}
                                                            />
                                                        </button>
                                                    )}
                                                </td>
                                            );
                                        })}
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            )}

            {toAdd && (
                <TimetableEntryDrawer
                    initialSessionId={toAdd.session_id}
                    sessions={sessions}
                    days={sortedDays}
                    classSubjects={classSubjectsQuery.data ?? []}
                    classSubjectLabel={classSubjectLabel}
                    busy={saveMutation.isPending}
                    onSave={queueCreate}
                    onClose={() => setToAdd(null)}
                />
            )}

            {toEdit && (
                <TimetableEntryDrawer
                    entry={toEdit}
                    initialSessionId={toEdit.session_id}
                    sessions={sessions}
                    days={sortedDays}
                    classSubjects={classSubjectsQuery.data ?? []}
                    classSubjectLabel={classSubjectLabel}
                    busy={saveMutation.isPending}
                    onSave={(data) =>
                        queueUpdate({
                            id: toEdit.timetable_id,
                            ...data,
                        })
                    }
                    onClose={() => setToEdit(null)}
                />
            )}

            {toRemove && (
                <ConfirmDialog
                    title="حذف الحصة من الجدول"
                    message={`سيتم حذف حصة "${classSubjectLabel(toRemove.class_subject_id)}" من الجدول الدراسي.`}
                    danger
                    busy={saveMutation.isPending}
                    onConfirm={() =>
                        queueDelete(toRemove.timetable_id)
                    }
                    onCancel={() => setToRemove(null)}
                />
            )}
        </div>
    );
}

function TimetableEntryDrawer({
    entry,
    initialSessionId,
    sessions,
    days,
    classSubjects,
    classSubjectLabel,
    busy,
    onSave,
    onClose,
}: {
    entry?: TimetableEntry;
    initialSessionId: number;
    sessions: Session[];
    days: SchoolDay[];
    classSubjects: ClassSubject[];
    classSubjectLabel: (id: number) => string;
    busy: boolean;
    onSave: (data: { session_id: number; class_subject_id: number }) => void;
    onClose: () => void;
}) {
    const [sessionId, setSessionId] = useState(initialSessionId);
    const [classSubjectId, setClassSubjectId] = useState(
        entry?.class_subject_id ?? classSubjects[0]?.class_subject_id ?? 0,
    );
    const dayById = new Map(days.map((day) => [day.day_id, day.day]));
    const canSave = sessionId > 0 && classSubjectId > 0;

    return (
        <Drawer
            title={entry ? "تعديل حصة جدول" : "إضافة حصة إلى الجدول"}
            onClose={onClose}
            footer={
                <>
                    <button
                        className="btn btn--secondary"
                        onClick={onClose}
                        disabled={busy}
                    >
                        إلغاء
                    </button>
                    <button
                        className="btn btn--primary"
                        disabled={busy || !canSave}
                        onClick={() =>
                            onSave({
                                session_id: sessionId,
                                class_subject_id: classSubjectId,
                            })
                        }
                    >
                        {busy ? "جارٍ الحفظ..." : "حفظ"}
                    </button>
                </>
            }
        >
            <Field label="الحصة الزمنية">
                <select
                    className="input"
                    value={sessionId}
                    onChange={(event) =>
                        setSessionId(Number(event.target.value))
                    }
                >
                    {sessions.map((session) => (
                        <option
                            key={session.session_id}
                            value={session.session_id}
                        >
                            {weekdayLabel(
                                dayById.get(session.day_id) ?? "SUNDAY",
                            )}{" "}
                            · {formatTime(session.start_time)}–
                            {formatTime(session.end_time)}
                        </option>
                    ))}
                </select>
            </Field>
            <Field label="المادة والفصل">
                <select
                    className="input"
                    value={classSubjectId}
                    onChange={(event) =>
                        setClassSubjectId(Number(event.target.value))
                    }
                >
                    {classSubjects.length === 0 && (
                        <option value={0}>لا توجد مواد مرتبطة بفصول بعد</option>
                    )}
                    {classSubjects.map((classSubject) => (
                        <option
                            key={classSubject.class_subject_id}
                            value={classSubject.class_subject_id}
                        >
                            {classSubjectLabel(classSubject.class_subject_id)}
                        </option>
                    ))}
                </select>
            </Field>
        </Drawer>
    );
}

function openTimetablePrintView({
    academicYearName,
    days,
    sessions,
    classes,
    entries,
    classSubjects,
    subjectName,
    teacherName,
}: {
    academicYearName: string;
    days: SchoolDay[];
    sessions: Session[];
    classes: SchoolClass[];
    entries: TimetableEntry[];
    classSubjects: ClassSubject[];
    subjectName: (id: number) => string;
    teacherName: (id: number) => string;
}): boolean {
    const printWindow = window.open("", "_blank");
    if (!printWindow) return false;

    const classIds = new Set(classes.map((item) => item.class_id));
    const assignmentById = new Map(
        classSubjects.map((item) => [item.class_subject_id, item]),
    );
    const entriesBySessionAndClass = new Map<
        number,
        Map<number, TimetableEntry[]>
    >();
    for (const entry of entries) {
        const assignment = assignmentById.get(entry.class_subject_id);
        if (!assignment || !classIds.has(assignment.class_id)) continue;
        const rows =
            entriesBySessionAndClass.get(entry.session_id) ??
            new Map<number, TimetableEntry[]>();
        rows.set(assignment.class_id, [
            ...(rows.get(assignment.class_id) ?? []),
            entry,
        ]);
        entriesBySessionAndClass.set(entry.session_id, rows);
    }

    const dayById = new Map(days.map((day) => [day.day_id, day]));
    const orderedSessions = [...sessions].sort((left, right) => {
        const leftDay = WEEK_ORDER.indexOf(
            dayById.get(left.day_id)?.day ?? "SUNDAY",
        );
        const rightDay = WEEK_ORDER.indexOf(
            dayById.get(right.day_id)?.day ?? "SUNDAY",
        );
        return (
            leftDay - rightDay ||
            left.start_time.localeCompare(right.start_time) ||
            left.session_id - right.session_id
        );
    });
    const language = getActiveLanguage();
    const escape = (value: string) =>
        value.replace(
            /[&<>'"]/g,
            (character) =>
                ({
                    "&": "&amp;",
                    "<": "&lt;",
                    ">": "&gt;",
                    "'": "&#39;",
                    '"': "&quot;",
                })[character]!,
        );
    const tableRows = orderedSessions
        .map((session) => {
            const assignments = entriesBySessionAndClass.get(
                session.session_id,
            );
            const cells = classes.map((classItem) => {
                const entriesForClass =
                    assignments?.get(classItem.class_id) ?? [];
                if (entriesForClass.length === 0) return "<td>—</td>";
                const labels = entriesForClass.map((entry) => {
                    const assignment = assignmentById.get(
                        entry.class_subject_id,
                    )!;
                    return `<strong>${escape(subjectName(assignment.subject_id))}</strong><br><span>${escape(teacherName(assignment.teacher_id))}</span>`;
                });
                return `<td>${labels.join("<hr>")}</td>`;
            });
            return `<tr><th>${escape(weekdayLabel(dayById.get(session.day_id)?.day ?? "—"))}</th><th>${escape(`${formatTime(session.start_time)}–${formatTime(session.end_time)}`)}</th>${cells.join("")}</tr>`;
        })
        .join("");
    const title = localize("الجدول الدراسي");
    const dayHeader = localize("اليوم");
    const sessionHeader = localize("الحصة");
    const yearHeader = localize("العام الدراسي");

    printWindow.document.write(`<!doctype html>
<html lang="${language}" dir="${language === "ar" ? "rtl" : "ltr"}">
  <head>
    <meta charset="utf-8">
    <title>${escape(title)} — ${escape(academicYearName)}</title>
    <style>
      @page { size: A3 landscape; margin: 10mm; }
      * { box-sizing: border-box; }
      body { font-family: Arial, sans-serif; color: #172033; margin: 0; }
      h1 { font-size: 20px; margin: 0 0 4px; }
      p { margin: 0 0 16px; color: #4b5568; }
      table { width: 100%; border-collapse: collapse; font-size: 9px; }
      th, td { border: 1px solid #9ba7ba; padding: 6px; text-align: start; vertical-align: top; min-width: 72px; }
      thead th { background: #e8eef9; font-weight: 700; }
      tbody th { background: #f6f8fc; white-space: nowrap; }
      td span { color: #4b5568; font-size: 8px; }
      td hr { border: 0; border-top: 1px solid #d7deea; margin: 5px 0; }
      thead { display: table-header-group; }
      tr { break-inside: avoid; page-break-inside: avoid; }
    </style>
  </head>
  <body>
    <h1>${escape(title)}</h1>
    <p>${escape(yearHeader)}: ${escape(academicYearName)}</p>
    <table>
      <thead><tr><th>${escape(dayHeader)}</th><th>${escape(sessionHeader)}</th>${classes.map((classItem) => `<th>${escape(classItem.name)}</th>`).join("")}</tr></thead>
      <tbody>${tableRows}</tbody>
    </table>
  </body>
</html>`);
    printWindow.document.close();
    printWindow.focus();
    window.setTimeout(() => printWindow.print(), 250);
    return true;
}

function SessionsTab() {
    const { can, isAdmin } = useAuth();
    const { push } = useToast();
    const queryClient = useQueryClient();
    const [showAddDay, setShowAddDay] = useState(false);
    const [showAddSession, setShowAddSession] = useState(false);
    const [editingDayId, setEditingDayId] = useState<number | null>(null);
    const [editingSessionId, setEditingSessionId] = useState<number | null>(
        null,
    );

    const daysQuery = useQuery({
        queryKey: ["days"],
        queryFn: () => DaysApi.list(),
    });
    const sessionsQuery = useQuery({
        queryKey: ["sessions"],
        queryFn: () => SessionsApi.list({ page_size: 100 }),
    });

    const canManage = isAdmin || can("timetable.manage");

    const updateDayMutation = useMutation({
        mutationFn: (data: { id: number; day: WeekDay }) =>
            DaysApi.update(data.id, data.day),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["days"] });
            push("تم تحديث اليوم", "success");
            setEditingDayId(null);
        },
        onError: (err) => push(extractApiError(err).message, "danger"),
    });

    const removeDayMutation = useMutation({
        mutationFn: (id: number) => DaysApi.remove(id),
        onSuccess: () => queryClient.invalidateQueries({ queryKey: ["days"] }),
        onError: (err) => push(extractApiError(err).message, "danger"),
    });

    const updateSessionMutation = useMutation({
        mutationFn: (data: {
            id: number;
            day_id: number;
            start_time: string;
            end_time: string;
        }) =>
            SessionsApi.update(data.id, {
                day_id: data.day_id,
                start_time: data.start_time,
                end_time: data.end_time,
            }),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["sessions"] });
            push("تم تحديث الحصة", "success");
            setEditingSessionId(null);
        },
        onError: (err) => push(extractApiError(err).message, "danger"),
    });

    const removeSessionMutation = useMutation({
        mutationFn: (id: number) => SessionsApi.remove(id),
        onSuccess: () =>
            queryClient.invalidateQueries({ queryKey: ["sessions"] }),
        onError: (err) => push(extractApiError(err).message, "danger"),
    });

    return (
        <div className="form-grid">
            <div className="card">
                <div className="card__header">
                    <h2>أيام الدوام</h2>
                    {canManage && (
                        <button
                            className="btn btn--secondary btn--sm"
                            onClick={() => setShowAddDay(true)}
                        >
                            <Icon name="plus" width={14} height={14} />
                            إضافة يوم
                        </button>
                    )}
                </div>
                <div className="card__body">
                    <ul className="stack-sm">
                        {(daysQuery.data ?? []).map((d) =>
                            editingDayId === d.day_id ? (
                                <li
                                    key={d.day_id}
                                    style={{
                                        padding: "6px 0",
                                        display: "flex",
                                        gap: 8,
                                        alignItems: "center",
                                    }}
                                >
                                    <select
                                        className="input"
                                        defaultValue={d.day}
                                        onChange={(e) =>
                                            updateDayMutation.mutate({
                                                id: d.day_id,
                                                day: e.target.value as WeekDay,
                                            })
                                        }
                                    >
                                        {WEEK_ORDER.map((w) => (
                                            <option key={w} value={w}>
                                                {weekdayLabel(w)}
                                            </option>
                                        ))}
                                    </select>
                                    <button
                                        className="btn btn--ghost btn--sm"
                                        onClick={() => setEditingDayId(null)}
                                    >
                                        إلغاء
                                    </button>
                                </li>
                            ) : (
                                <li
                                    key={d.day_id}
                                    className="flex-between"
                                    style={{ padding: "6px 0" }}
                                >
                                    <span>{weekdayLabel(d.day)}</span>
                                    {canManage && (
                                        <div
                                            style={{ display: "flex", gap: 4 }}
                                        >
                                            <button
                                                className="icon-btn"
                                                onClick={() =>
                                                    setEditingDayId(d.day_id)
                                                }
                                            >
                                                <Icon
                                                    name="edit"
                                                    width={14}
                                                    height={14}
                                                />
                                            </button>
                                            <button
                                                className="icon-btn"
                                                onClick={() =>
                                                    removeDayMutation.mutate(
                                                        d.day_id,
                                                    )
                                                }
                                            >
                                                <Icon
                                                    name="trash"
                                                    width={14}
                                                    height={14}
                                                    className="text-danger"
                                                />
                                            </button>
                                        </div>
                                    )}
                                </li>
                            ),
                        )}
                        {daysQuery.data?.length === 0 && (
                            <p className="muted">لم تتم إضافة أيام بعد</p>
                        )}
                    </ul>
                </div>
            </div>

            <div className="card">
                <div className="card__header">
                    <h2>الحصص الزمنية</h2>
                    {canManage && (
                        <button
                            className="btn btn--secondary btn--sm"
                            onClick={() => setShowAddSession(true)}
                        >
                            <Icon name="plus" width={14} height={14} />
                            إضافة حصة
                        </button>
                    )}
                </div>
                <div className="card__body">
                    <ul className="stack-sm">
                        {(sessionsQuery.data?.items ?? []).map((s) => {
                            const day = daysQuery.data?.find(
                                (d) => d.day_id === s.day_id,
                            );
                            if (editingSessionId === s.session_id) {
                                return (
                                    <SessionEditRow
                                        key={s.session_id}
                                        session={s}
                                        days={daysQuery.data ?? []}
                                        busy={updateSessionMutation.isPending}
                                        onSave={(data) =>
                                            updateSessionMutation.mutate({
                                                id: s.session_id,
                                                ...data,
                                            })
                                        }
                                        onCancel={() =>
                                            setEditingSessionId(null)
                                        }
                                    />
                                );
                            }
                            return (
                                <li
                                    key={s.session_id}
                                    className="flex-between"
                                    style={{ padding: "6px 0" }}
                                >
                                    <span className="mono-num">
                                        {day ? weekdayLabel(day.day) : ""} ·{" "}
                                        {formatTime(s.start_time)}–
                                        {formatTime(s.end_time)}
                                    </span>
                                    {canManage && (
                                        <div
                                            style={{ display: "flex", gap: 4 }}
                                        >
                                            <button
                                                className="icon-btn"
                                                onClick={() =>
                                                    setEditingSessionId(
                                                        s.session_id,
                                                    )
                                                }
                                            >
                                                <Icon
                                                    name="edit"
                                                    width={14}
                                                    height={14}
                                                />
                                            </button>
                                            <button
                                                className="icon-btn"
                                                onClick={() =>
                                                    removeSessionMutation.mutate(
                                                        s.session_id,
                                                    )
                                                }
                                            >
                                                <Icon
                                                    name="trash"
                                                    width={14}
                                                    height={14}
                                                    className="text-danger"
                                                />
                                            </button>
                                        </div>
                                    )}
                                </li>
                            );
                        })}
                        {sessionsQuery.data?.items?.length === 0 && (
                            <p className="muted">لم تتم إضافة حصص بعد</p>
                        )}
                    </ul>
                </div>
            </div>

            {showAddDay && (
                <AddDayDrawer onClose={() => setShowAddDay(false)} />
            )}
            {showAddSession && (
                <AddSessionDrawer
                    onClose={() => setShowAddSession(false)}
                    days={daysQuery.data ?? []}
                />
            )}
        </div>
    );
}

function SessionEditRow({
    session,
    days,
    busy,
    onSave,
    onCancel,
}: {
    session: { day_id: number; start_time: string; end_time: string };
    days: { day_id: number; day: WeekDay }[];
    busy: boolean;
    onSave: (data: {
        day_id: number;
        start_time: string;
        end_time: string;
    }) => void;
    onCancel: () => void;
}) {
    const [dayId, setDayId] = useState(session.day_id);
    const [start, setStart] = useState(session.start_time.slice(0, 5));
    const [end, setEnd] = useState(session.end_time.slice(0, 5));

    return (
        <li
            style={{
                padding: "6px 0",
                display: "flex",
                gap: 6,
                alignItems: "center",
                flexWrap: "wrap",
            }}
        >
            <select
                className="input"
                value={dayId}
                onChange={(e) => setDayId(Number(e.target.value))}
            >
                {days.map((d) => (
                    <option key={d.day_id} value={d.day_id}>
                        {weekdayLabel(d.day)}
                    </option>
                ))}
            </select>
            <input
                className="input"
                type="time"
                value={start}
                onChange={(e) => setStart(e.target.value)}
            />
            <input
                className="input"
                type="time"
                value={end}
                onChange={(e) => setEnd(e.target.value)}
            />
            <button
                className="btn btn--primary btn--sm"
                disabled={busy}
                onClick={() =>
                    onSave({ day_id: dayId, start_time: start, end_time: end })
                }
            >
                حفظ
            </button>
            <button className="btn btn--ghost btn--sm" onClick={onCancel}>
                إلغاء
            </button>
        </li>
    );
}

function AddDayDrawer({ onClose }: { onClose: () => void }) {
    const { push } = useToast();
    const queryClient = useQueryClient();
    const [day, setDay] = useState<WeekDay>("SUNDAY");
    const [error, setError] = useState<string | null>(null);

    const mutation = useMutation({
        mutationFn: () => DaysApi.create(day),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["days"] });
            push("تمت إضافة اليوم", "success");
            onClose();
        },
        onError: (err) => setError(extractApiError(err).message),
    });

    return (
        <Drawer
            title="إضافة يوم دوام"
            onClose={onClose}
            footer={
                <>
                    <button className="btn btn--secondary" onClick={onClose}>
                        إلغاء
                    </button>
                    <button
                        className="btn btn--primary"
                        onClick={() => mutation.mutate()}
                        disabled={mutation.isPending}
                    >
                        حفظ
                    </button>
                </>
            }
        >
            {error && <div className="banner banner--danger">{error}</div>}
            <Field label="اليوم">
                <select
                    className="input"
                    value={day}
                    onChange={(e) => setDay(e.target.value as WeekDay)}
                >
                    {WEEK_ORDER.map((d) => (
                        <option key={d} value={d}>
                            {weekdayLabel(d)}
                        </option>
                    ))}
                </select>
            </Field>
        </Drawer>
    );
}

function AddSessionDrawer({
    onClose,
    days,
}: {
    onClose: () => void;
    days: { day_id: number; day: WeekDay }[];
}) {
    const { push } = useToast();
    const queryClient = useQueryClient();
    const [dayId, setDayId] = useState<number | "">("");
    const [start, setStart] = useState("08:00");
    const [end, setEnd] = useState("08:45");
    const [error, setError] = useState<string | null>(null);

    const mutation = useMutation({
        mutationFn: () =>
            SessionsApi.create({
                day_id: Number(dayId),
                start_time: start,
                end_time: end,
            }),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["sessions"] });
            push("تمت إضافة الحصة", "success");
            onClose();
        },
        onError: (err) => setError(extractApiError(err).message),
    });

    return (
        <Drawer
            title="إضافة حصة زمنية"
            onClose={onClose}
            footer={
                <>
                    <button className="btn btn--secondary" onClick={onClose}>
                        إلغاء
                    </button>
                    <button
                        className="btn btn--primary"
                        disabled={!dayId || mutation.isPending}
                        onClick={() => mutation.mutate()}
                    >
                        حفظ
                    </button>
                </>
            }
        >
            {error && <div className="banner banner--danger">{error}</div>}
            <Field label="اليوم">
                <select
                    className="input"
                    value={dayId}
                    onChange={(e) => setDayId(Number(e.target.value))}
                >
                    <option value="">اختر اليوم</option>
                    {days.map((d) => (
                        <option key={d.day_id} value={d.day_id}>
                            {weekdayLabel(d.day)}
                        </option>
                    ))}
                </select>
            </Field>
            <div className="form-grid">
                <Field label="وقت البداية">
                    <input
                        className="input"
                        type="time"
                        value={start}
                        onChange={(e) => setStart(e.target.value)}
                    />
                </Field>
                <Field label="وقت النهاية">
                    <input
                        className="input"
                        type="time"
                        value={end}
                        onChange={(e) => setEnd(e.target.value)}
                    />
                </Field>
            </div>
        </Drawer>
    );
}
