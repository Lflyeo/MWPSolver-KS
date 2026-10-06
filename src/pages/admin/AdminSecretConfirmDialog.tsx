import { useCallback, useEffect, useRef, useState } from 'react';
import { Lock, ShieldAlert } from 'lucide-react';

type ConfirmOptions = {
  title?: string;
  description: string;
  confirmLabel?: string;
};

export function AdminSecretConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  onCancel,
  onConfirm,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  onCancel: () => void;
  onConfirm: (secret: string) => void;
}) {
  const [secret, setSecret] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!open) return;
    setSecret('');
    const t = window.setTimeout(() => inputRef.current?.focus(), 30);
    return () => window.clearTimeout(t);
  }, [open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/50 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="admin-secret-confirm-title"
        className="bg-white rounded-xl shadow-xl w-full max-w-md overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-4 border-b border-slate-100 flex items-start gap-3">
          <div className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-red-50 text-red-600">
            <ShieldAlert size={18} />
          </div>
          <div>
            <h2 id="admin-secret-confirm-title" className="text-lg font-semibold text-slate-800">
              {title}
            </h2>
            <p className="text-sm text-slate-500 mt-1 whitespace-pre-line">{description}</p>
          </div>
        </div>
        <form
          className="p-5 space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            const value = secret.trim();
            if (!value) return;
            onConfirm(value);
          }}
        >
          <div>
            <label htmlFor="admin-delete-secret" className="block text-sm font-medium text-slate-700 mb-1.5">
              请再次输入管理员密钥
            </label>
            <div className="relative">
              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={16} />
              <input
                ref={inputRef}
                id="admin-delete-secret"
                type="password"
                value={secret}
                onChange={(e) => setSecret(e.target.value)}
                placeholder="ADMIN_SECRET"
                autoComplete="off"
                className="w-full pl-9 pr-3 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-red-300"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onCancel}
              className="px-4 py-2 rounded-lg border text-sm hover:bg-slate-50"
            >
              取消
            </button>
            <button
              type="submit"
              disabled={!secret.trim()}
              className="px-4 py-2 rounded-lg bg-red-600 text-white text-sm hover:bg-red-500 disabled:opacity-50"
            >
              {confirmLabel}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export function useAdminSecretConfirm() {
  const resolveRef = useRef<((secret: string | null) => void) | null>(null);
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState('确认删除');
  const [description, setDescription] = useState('');
  const [confirmLabel, setConfirmLabel] = useState('确认删除');

  const finish = useCallback((secret: string | null) => {
    resolveRef.current?.(secret);
    resolveRef.current = null;
    setOpen(false);
  }, []);

  const requestSecret = useCallback((opts: ConfirmOptions) => {
    return new Promise<string | null>((resolve) => {
      resolveRef.current?.(null);
      resolveRef.current = resolve;
      setTitle(opts.title ?? '确认删除');
      setDescription(opts.description);
      setConfirmLabel(opts.confirmLabel ?? '确认删除');
      setOpen(true);
    });
  }, []);

  const dialog = (
    <AdminSecretConfirmDialog
      open={open}
      title={title}
      description={description}
      confirmLabel={confirmLabel}
      onCancel={() => finish(null)}
      onConfirm={(secret) => finish(secret)}
    />
  );

  return { requestSecret, dialog };
}
