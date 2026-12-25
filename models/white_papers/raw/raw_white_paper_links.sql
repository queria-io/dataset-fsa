{# 掲載ページにある PDF へのリンク (fsa._source.white_paper_links) を、取得したままの形で読む #}

select * from {{ source('white_paper_source', 'white_paper_links') }}
