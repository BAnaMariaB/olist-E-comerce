{# Row-level security. docs/security.md explains the rules, security/check.py tests them. #}

{# Runs before every build. The two groups hold the rights to read tables; see `grants` in the models. #}
{% macro prepare_security() %}
    {% for group in ['marts_regional', 'marts_all'] %}
        {{ create_role(group, 'nologin') }}
    {% endfor %}
    create schema if not exists marts;
    grant usage on schema marts to marts_regional, marts_all;

    -- The states that the connected user may see. The first build has no tables yet, so the body is not checked.
    set local check_function_bodies = off;
    create or replace function marts.my_states() returns setof text language sql stable rows 27 as $$
        select states.state
        from marts.dim_state as states
        inner join marts.security_user_region as users using (region)
        where users.database_role = current_user
    $$;
{% endmacro %}

{# One login per database role in the list of users. The password only protects a database on this computer. #}
{% macro create_logins() %}
    {% if execute %}
        {% for role in run_query('select distinct database_role, access_group from ' ~ this ~ ' order by 1') %}
            {{ create_role(role[0], "login password '" ~ env_var('ROLE_PASSWORD', 'olist-local-1') ~ "' in role " ~ role[1]) }}
        {% endfor %}
    {% endif %}
{% endmacro %}

{# Roles belong to the whole server, so another database may have created this one already, even a moment ago. #}
{% macro create_role(name, options) %}
    do $$ begin
        create role {{ name }} {{ options }};
    exception when duplicate_object or unique_violation then null;
    end $$;
{% endmacro %}

{# Only rows that meet the condition are visible. The owner of the table, dbt, is not restricted.
   A rebuilt table loses its policy, so this runs after every build of the table. #}
{% macro restrict_rows(condition) %}
    alter table {{ this }} enable row level security;
    drop policy if exists own_rows on {{ this }};
    create policy own_rows on {{ this }} for select using ({{ condition }});
{% endmacro %}

{# Only rows of the user's own regions are visible. `state` is the column with the state of the customer.
   The list is read once per query, not once per row. #}
{% macro restrict_to_region(state) %}
    {{ restrict_rows(state ~ ' = any (array(select marts.my_states()))') }}
{% endmacro %}
