1. build in frontmatter: MUST NOT BE, only if it is an exception to a rule.
   extract it out into cascade. (hugo.toml). Extract it out of all now existing
   data types & also posts.
2. repetition: MUST NOT BE, that's to say if the data is not language-dependant,
   it should be extracted to one place and one place only. ideally to live in a
   page bundle.
3. remove from projects the pride & difficulty
4. update all archetypes to match highlights/ or projects/
5. put as much as makes sense into theme - it is definitely data-types aware so
   eg the cascade should live in it
6. all values should assume they are language-dependant. in layouts, first will
   try to get language specific value and if that fails, it will default to
   english variant. (if it is such, it should be dot-underlined and on
   hover/focus a tooltip should announce that I did not provide that text
   with a translation and therefore it fallbacks to english. on build, it should
   compile a markdown/txt list for me which lists for all languages all the 
   places where translation is missing.) create a partial for this & use it
   everywhere. you must create a pattern which is reusable over any place.
