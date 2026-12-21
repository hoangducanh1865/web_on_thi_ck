import { useEffect, useRef, useState } from 'preact/hooks';
import { fitForUpload, UploadError } from '../essay/compress.js';
import { mathText } from '../essay/mathtext.js';
import { gradeEssay } from './grading.js';

function MathText({ text }) {
  const [html, setHtml] = useState('');
  useEffect(() => {
    let alive = true;
    mathText(text ?? '').then((out) => alive && setHtml(out));
    return () => {
      alive = false;
    };
  }, [text]);
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}

function Result({ value }) {
  return (
    <div class="grade">
      <p class="score">
        <strong>
          {value.total}/{value.max}
        </strong>
        <span class="muted small">
          {value.cached ? 'Kết quả đã lưu' : 'Vừa chấm'} · {value.model}
        </span>
      </p>
      {!value.legible && <p class="notice bad">Không đọc được bài làm, nên chưa thể chấm. Hãy chụp lại rõ hơn.</p>}
      <ol class="steps">
        {value.steps.map((step) => (
          <li key={step.id}>
            <span class="grow">
              <strong>{step.title}</strong>
              <span class="small">
                <MathText text={step.justification} />
              </span>
            </span>
            <span class="tag">
              {step.awarded}/{step.max}
            </span>
          </li>
        ))}
      </ol>
      {value.transcript && (
        <details class="small">
          <summary>AI đọc bài làm của bạn như sau</summary>
          <p class="prewrap">
            <MathText text={value.transcript} />
          </p>
        </details>
      )}
    </div>
  );
}

function Body({ q, value, onChange, locked }) {
  const input = useRef(null);
  const [files, setFiles] = useState([]);
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState('');

  const choose = (event) => {
    setFiles([...event.currentTarget.files]);
    setError('');
  };

  const submit = async () => {
    setError('');
    setStatus('preparing');
    try {
      const prepared = await fitForUpload(files);
      setStatus('grading');
      const form = new FormData();
      form.append('questionId', q.id);
      prepared.forEach((f) => form.append('file', f.blob, f.name));
      const res = await fetch('/api/grade', { method: 'POST', body: form });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new UploadError(body.error ?? 'Máy chủ chấm bài đang gặp lỗi. Hãy thử lại sau.');
      onChange(body);
    } catch (e) {
      setError(e instanceof UploadError ? e.message : 'Không gửi được bài. Hãy kiểm tra kết nối và thử lại.');
    } finally {
      setStatus('idle');
    }
  };

  if (locked) return value ? <Result value={value} /> : <p class="muted">Chưa nộp bài cho câu này.</p>;
  return (
    <div class="essay">
      <label class="drop">
        <span>Chọn ảnh hoặc PDF bài làm viết tay</span>
        <input ref={input} type="file" accept="image/*,.heic,.heif,application/pdf" multiple onChange={choose} />
      </label>
      {files.length > 0 && (
        <p class="muted small">
          Đã chọn {files.length} tệp: {files.map((f) => f.name).join(', ')}
        </p>
      )}
      {error && (
        <p class="notice bad" role="alert">
          {error}
        </p>
      )}
      <button type="button" class="primary" disabled={!files.length || status !== 'idle'} onClick={submit}>
        {status === 'preparing' ? 'Đang nén ảnh…' : status === 'grading' ? 'AI đang chấm, có thể mất một phút…' : 'Nộp và chấm bài'}
      </button>
      {value && <Result value={value} />}
    </div>
  );
}

export const essay = {
  Body,
  grade: gradeEssay,
  answered: (value) => Boolean(value),
  instant: () => false,
  pick: (q, value) => value,
  ownReveal: true, // Body has its own submit and result, so the quiz adds no check button
};
