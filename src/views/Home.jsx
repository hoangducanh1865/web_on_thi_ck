import { useEffect, useState } from 'preact/hooks';
import { loadRegistry } from '../data.js';

function Rows({ items }) {
  return (
    <ul class="rows">
      {items.map((s) => (
        <li key={s.href}>
          <a class="row" href={s.href}>
            <span class="grow">
              <strong>{s.name}</strong>
              <span class="muted small">{s.description}</span>
            </span>
            <span class="tag">{s.tag}</span>
          </a>
        </li>
      ))}
    </ul>
  );
}

const subjectRow = (s) => ({ ...s, href: `#/s/${s.id}`, tag: s.code });

// The home page, or the page of one group of subjects such as Physical AI.
export function Home({ group: groupId }) {
  const [registry, setRegistry] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    loadRegistry()
      .then(setRegistry)
      .catch(() => setFailed(true));
  }, []);
  if (failed) return <p class="notice bad">Không tải được dữ liệu. Hãy kiểm tra kết nối và tải lại trang.</p>;
  if (!registry) return <p class="muted loading">Đang tải…</p>;
  const { subjects, groups = [], exams } = registry;
  const members = (id) => subjects.filter((s) => s.group === id);
  if (groupId) {
    const group = groups.find((g) => g.id === groupId);
    if (!group) return <p class="notice bad">Không tìm thấy nhóm môn này.</p>;
    return (
      <>
        <h1>{group.name}</h1>
        <p class="muted">{group.description}</p>
        <Rows items={members(group.id).map(subjectRow)} />
      </>
    );
  }
  return (
    <>
      {exams && <ExamSchedule exams={exams} subjects={subjects} />}
      <h1>Chọn môn ôn tập</h1>
      <Rows items={subjects.filter((s) => !s.group).map(subjectRow)} />
      {groups.length > 0 && (
        <>
          <h2>Hướng nghiên cứu</h2>
          <Rows
            items={groups.map((g) => ({ ...g, href: `#/g/${g.id}`, tag: members(g.id).map((s) => s.code).join(', ') }))}
          />
        </>
      )}
    </>
  );
}

const DAY = 86400000;
const WEEKDAY = ['Chủ nhật', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7'];

function daysLeft(date) {
  const now = new Date();
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((Date.parse(date) - today) / DAY);
}

function ExamSchedule({ exams, subjects }) {
  const byCode = Object.fromEntries(subjects.map((s) => [s.code, s.id]));
  const items = exams.items.map((e) => ({ ...e, left: daysLeft(e.date) }));
  const upcoming = items.filter((e) => e.left >= 0);
  const next = upcoming[0];
  return (
    <section class="schedule">
      <h1>Lịch thi</h1>
      <p class="muted small">{exams.term}</p>
      {next ? (
        <p class="notice next-exam">
          Học trước: <strong>{next.name}</strong>,{' '}
          {next.left === 0 ? 'thi hôm nay' : `còn ${next.left} ngày`} ({next.time}, {next.room}).
        </p>
      ) : (
        <p class="notice">Đã thi xong tất cả các môn.</p>
      )}
      <div class="table-wrap">
        <table class="exam-table">
          <thead>
            <tr><th>Ngày thi</th><th>Giờ</th><th>Môn</th><th>Mã lớp</th><th>Phòng</th><th>Còn</th></tr>
          </thead>
          <tbody>
            {items.map((e) => {
              const d = new Date(`${e.date}T00:00:00`);
              const id = byCode[e.code];
              return (
                <tr key={e.code} class={e.left < 0 ? 'past' : e === next ? 'next' : ''}>
                  <td>{WEEKDAY[d.getDay()]}, {e.date.split('-').reverse().join('/')}</td>
                  <td>{e.time} (Kíp {e.slot})</td>
                  <td>
                    {id ? <a href={`#/s/${id}`}>{e.name}</a> : e.name} <span class="muted small">({e.code})</span>
                    {e.note && <span class="muted small"> {e.note}</span>}
                  </td>
                  <td>{e.class}</td>
                  <td>{e.room}</td>
                  <td>{e.left < 0 ? 'Đã thi' : e.left === 0 ? 'Hôm nay' : `${e.left} ngày`}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
