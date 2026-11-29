{% macro today_sgt() %}
    -- Today's date in Singapore, whatever the time zone of the computer running the build:
    -- GitHub Actions runs in UTC, the laptop in Singapore time, and they must agree.
    cast(current_timestamp at time zone 'Asia/Singapore' as date)
{% endmacro %}
