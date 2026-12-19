-- dpdpa.wiki privacy notice (specs/wiki-privacy-notice/evals.md, E7).
-- Project: DPDPA-Knowledge-Infra (hgjxuljgfbmlgcsagorj). Applied by Dilip, not by an agent.
--
-- 1. Only the checklist form writes to public.subscribers, and nothing in the
--    site reads it. The read policy below let any signed-in user read every
--    address, so it goes. The service role (dashboard, server jobs) still reads.
-- 2. The notice promises deletion 12 months after sign-up at the latest.
--    A daily job keeps that promise. Deletion once the checklist is sent
--    belongs to the sender, which does not exist yet.
--
-- Revert:
--   create policy "Authenticated can read subscribers" on public.subscribers
--     for select to authenticated using (true);
--   select cron.unschedule('subscribers-delete-after-12-months');

begin;

drop policy if exists "Authenticated can read subscribers" on public.subscribers;

create extension if not exists pg_cron;

select cron.schedule(
  'subscribers-delete-after-12-months',
  '17 3 * * *',  -- 03:17 UTC daily
  $$delete from public.subscribers where created_at < now() - interval '12 months'$$
);

commit;

-- Check after applying (read-only):
--   select polname, polcmd, array(select rolname from pg_roles where oid = any(polroles))
--     from pg_policy where polrelid = 'public.subscribers'::regclass;
--     → one row: "Anyone can subscribe", a (insert), {authenticated,anon}
--   select jobname, schedule, command from cron.job where jobname = 'subscribers-delete-after-12-months';
--     → one row
