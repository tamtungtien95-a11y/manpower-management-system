-- Additive only; no changes to V72 tables or records.
create table if not exists public.ist_report_log (
 id bigint generated always as identity primary key,
 report_date date not null,
 kind text not null check(kind in ('attendance','ot')),
 slot text check(slot in ('0930','2130','1700','0500')),
 status text not null check(status in ('sending','sent','check_required')),
 created_at timestamptz not null default now()
);
alter table public.ist_report_log enable row level security;
revoke all on public.ist_report_log from public, anon, authenticated;
grant select,insert,update on public.ist_report_log to service_role;
create unique index if not exists ist_report_once on public.ist_report_log(report_date,kind,slot) where slot is not null;
