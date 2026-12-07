begin;
-- Conserva las respuestas reales; no modifica solicitudes anteriores.
create or replace function public.maow_enviar(actor bigint, mascota bigint, respuestas jsonb)
returns void language plpgsql set search_path = public, pg_temp as $$
declare
    animal mascotas%rowtype;
    solicitud bigint;
begin
    select * into animal from mascotas where id_mascota = mascota for update;
    if not found or animal.estado_adopcion is distinct from 'Disponible' then
        raise exception 'La mascota ya no está disponible.';
    end if;
    if exists (select 1 from solicitudes where id_mascota = mascota and id_adoptante = actor
               and estado_solicitud in ('Pendiente','Aprobada')) then
        raise exception 'Ya tienes una solicitud activa para esta mascota.';
    end if;
    if jsonb_typeof(respuestas->'familia_de_acuerdo') is distinct from 'boolean'
       or jsonb_typeof(respuestas->'compromiso_gastos') is distinct from 'boolean'
       or coalesce(respuestas->>'tipo_vivienda','') not in ('Casa propia','Departamento','Renta')
       or jsonb_typeof(respuestas->'tiene_patio') is distinct from 'boolean' then
        raise exception 'Completa el cuestionario de aptitud.';
    end if;
    insert into solicitudes (id_adoptante,id_mascota,tipo_vivienda,tiene_patio,familia_de_acuerdo,
                             compromiso_gastos,motivo_adopcion,estado_solicitud,fecha_solicitud)
    values (actor,mascota,respuestas->>'tipo_vivienda',(respuestas->>'tiene_patio')::boolean,(respuestas->>'familia_de_acuerdo')::boolean,(respuestas->>'compromiso_gastos')::boolean,
            respuestas->>'motivo_adopcion','Pendiente',now())
    returning id_solicitud into solicitud;
    insert into notificaciones (id_usuario,id_solicitud,tipo,mensaje)
    values (animal.id_publicador,solicitud,'solicitud_recibida','Recibiste una solicitud para ' || animal.nombre || '.');
end $$;

revoke all on function public.maow_enviar(bigint,bigint,jsonb) from public, anon, authenticated;
grant execute on function public.maow_enviar(bigint,bigint,jsonb) to service_role;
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
