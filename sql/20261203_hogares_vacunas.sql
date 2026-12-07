begin;
alter table public.mascotas add column if not exists fotos_vacunas jsonb not null default '[]'::jsonb;
alter table public.mascotas add column if not exists cuidados jsonb not null default '{}'::jsonb;
alter table public.solicitudes add column if not exists evaluacion_hogar jsonb;

create or replace function public.adopet_enviar_v2(actor bigint, mascota bigint, respuestas jsonb)
returns void language plpgsql set search_path = public, pg_temp as $$
begin
    if not exists (select 1 from usuarios where id_usuario = actor and rol = 'Adoptante' and estado_cuenta = 'Activo') then
        raise exception 'La cuenta no puede enviar solicitudes.';
    end if;
    if jsonb_typeof(respuestas->'evaluacion_hogar') is distinct from 'object'
       or jsonb_typeof(respuestas->'evaluacion_hogar'->'fotos') is distinct from 'array' then
        raise exception 'Completa la evidencia del hogar.';
    end if;
    if jsonb_array_length(respuestas->'evaluacion_hogar'->'fotos') <> 2
       or respuestas->'evaluacion_hogar'->>'consentimiento' is distinct from 'true'
       or jsonb_typeof(respuestas->'evaluacion_hogar'->'permiso_vivienda') is distinct from 'boolean' then
        raise exception 'Completa la evidencia y los permisos del hogar.';
    end if;
    perform maow_enviar(actor, mascota, respuestas);
    update solicitudes set evaluacion_hogar = respuestas->'evaluacion_hogar'
    where id_adoptante = actor and id_mascota = mascota and estado_solicitud = 'Pendiente';
end $$;
revoke all on function public.adopet_enviar_v2(bigint,bigint,jsonb) from public, anon, authenticated;
grant execute on function public.adopet_enviar_v2(bigint,bigint,jsonb) to service_role;
commit;
