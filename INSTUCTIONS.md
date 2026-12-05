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

I imagine smth like that would be easily possible for example in
projects/.../record.toml:
```toml
kind = {en: "math/programming", cs: "hoho"}
```
but now I get smth like:
```bash
ERROR Invalid TOML in record.toml: template: _partials/record.html:8:36: executing "_partials/record.html"
 at <transform.Unmarshal>: error calling Unmarshal: "_stream.toml:3:11": unmarshal failed: toml: expected 
'=' after key
ERROR Rebuild failed: render: [en v1.0.0 guest] failed to render pages: render of "/home/vokolovic/Project
s/personal_website/content/projects/_index.en.md" failed: "/home/vokolovic/Projects/personal_website/theme
s/minimalist/layouts/projects/list.html:15:47": execute of template failed at <partial "l10n.html" (dict "
page" . "key" "title")>: error calling partial: "/home/vokolovic/Projects/personal_website/themes/minimali
st/layouts/partials/l10n.html:10:10": execute of template failed at <partial "l10n/resolve.html" .>: "/hom
e/vokolovic/Projects/personal_website/themes/minimalist/layouts/partials/l10n/resolve.html:26:77": execute
 of template failed at <transform.Unmarshal>: error calling Unmarshal: "_stream.toml:3:11": unmarshal fail
ed: toml: expected '=' after key
Web Server is available at http://localhost:1313/ (bind address 127.0.0.1)
Total in 6 ms
```
