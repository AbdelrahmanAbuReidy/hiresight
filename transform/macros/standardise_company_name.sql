{#
    Turns any company name into its standard form, for matching:
        "GOOGLE ASIA PACIFIC PTE. LTD."  ->  "google"
        "The Coca-Cola Company"          ->  "coca cola"

    Written once and used everywhere a company name is matched: the ads (step 5), the ACRA
    register and GeBIZ suppliers (step 6). If each side had its own copy of these rules, the
    copies would drift apart and matches would silently stop.

    Steps, inside out:
      1. lower case; drop a leading "the " and a leading number code ("7600 Accenture",
         "1011 United Overseas Bank"), which some job feeds prefix to the name; "&" becomes
         "and", so "Johnson & Johnson" and "Johnson and Johnson" meet
      2. keep letters in any alphabet and digits; everything else becomes a space
      3. collapse runs of spaces
      4. strip endings from the right, repeatedly: legal forms (pte ltd, inc, plc), place
         words (singapore, asia pacific), generic words (group, holdings, bank), a trailing
         "and", and duplicate-account numbers ("mixpanel 1")
#}

{% macro standardise_company_name(column) %}
    trim(regexp_replace(
        trim(regexp_replace(
            regexp_replace(
                regexp_replace(regexp_replace(lower(trim({{ column }})), '^(the |\d{3,} )', ''), '&', ' and ', 'g'),
                '[^\p{L}\p{N} ]', ' ', 'g'),
            '\s+', ' ', 'g')),
        '(\s(pte ltd|pte|private limited|private ltd|pvt ltd|pvt|sdn bhd|bhd|limited|ltd|inc|incorporated'
        || '|llc|llp|lp|l p|plc|corporation|corp|co|company|com|gmbh|ag|ab|se|sa|bv|nv|kk|pty|n a'
        || '|singapore|sg|sgp|s|asia pacific|apac|asia|southeast asia|south east asia|sea|international|intl|global'
        || '|group|holdings|holding|bank'
        || '|and|\d+))+$', ''))
{% endmacro %}
