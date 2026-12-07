begin;
create or replace function public.adopet_chat_salud(actor bigint, solicitud bigint, texto text)
returns jsonb language plpgsql set search_path = public, pg_temp as $$
begin
    perform 1 from mascotas m join solicitudes s using (id_mascota)
    where s.id_solicitud = solicitud and actor in (m.id_publicador,s.id_adoptante)
      and s.estado_solicitud in ('Pendiente','Aprobada')
    for update of m,s;
    if not found then raise exception 'La conversación está cerrada o no tienes acceso.'; end if;
    if texto is not null then
        if length(trim(texto)) not between 1 and 4000 then raise exception 'Mensaje vacío o demasiado largo.'; end if;
        insert into mensajes (id_solicitud,id_remitente,contenido) values (solicitud,actor,trim(texto));
        return '[]'::jsonb;
    end if;
    update mensajes set leido = true where id_solicitud = solicitud and id_remitente <> actor and not leido;
    return (select coalesce(jsonb_agg(jsonb_build_object('propio',id_remitente = actor,'contenido',contenido,
        'fecha_envio',fecha_envio,'leido',leido) order by fecha_envio,id_mensaje),'[]'::jsonb)
        from mensajes where id_solicitud = solicitud);
end $$;

revoke all on function public.adopet_chat_salud(bigint,bigint,text) from public, anon, authenticated;
grant execute on function public.adopet_chat_salud(bigint,bigint,text) to service_role;
alter table public.mascotas add column if not exists fecha_adopcion timestamptz;
create or replace function public.adopet_fecha_adopcion() returns trigger language plpgsql set search_path = public, pg_temp as $$
begin
    if new.estado_adopcion = 'Adoptada' and old.estado_adopcion is distinct from 'Adoptada' then
        new.fecha_adopcion := now();
    end if;
    return new;
end $$;
drop trigger if exists adopet_fecha_adopcion on public.mascotas;
create trigger adopet_fecha_adopcion before update of estado_adopcion on public.mascotas
for each row execute function public.adopet_fecha_adopcion();
create or replace function public.adopet_reporte_salud(actor bigint, mascota bigint, foto text, detalle text)
returns bigint language plpgsql set search_path = public, pg_temp as $$
declare nuevo bigint; refugio bigint;
begin
    select m.id_publicador into refugio from mascotas m join solicitudes s using(id_mascota)
    where m.id_mascota=mascota and m.estado_adopcion='Adoptada'
    and s.id_adoptante=actor and s.estado_solicitud='Aprobada' for update of m,s;
    if not found then raise exception 'Esta adopción no te pertenece o no está finalizada.'; end if;
    if length(trim(detalle)) not between 10 and 2000 or nullif(foto,'') is null then
        raise exception 'Adjunta una foto y describe su salud.';
    end if;
    insert into seguimientos(id_mascota,id_adoptante,foto_evidencia,comentario,fecha_reporte,alerta_maltrato,dictamen_admin)
    values(mascota,actor,foto,detalle,now(),false,'Sin Novedad') returning id_seguimiento into nuevo;
    insert into notificaciones(id_usuario,tipo,mensaje) values(refugio,'reporte_salud','Recibiste un nuevo reporte de salud. Revísalo en Seguimiento.');
    return nuevo;
end $$;
revoke all on function public.adopet_reporte_salud(bigint,bigint,text,text) from public, anon, authenticated;
grant execute on function public.adopet_reporte_salud(bigint,bigint,text,text) to service_role;
commit;
