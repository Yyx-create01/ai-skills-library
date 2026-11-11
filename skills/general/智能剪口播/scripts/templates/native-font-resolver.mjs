import {readdir,readFile,stat} from 'node:fs/promises';
import {join} from 'node:path';
import {homedir} from 'node:os';
import {createHash} from 'node:crypto';

// Resolve only the requested resource's existing native caches. Never invent a
// downloaded filename, copy fonts, or substitute a different resource.
export async function resolveNativeFontFiles({profile,fonts=profile.fonts,explicit={},cacheRoot=join(homedir(),'Movies/JianyingPro/User Data/Cache')}) {
  const result={};
  for(const [lang,uri] of Object.entries(fonts)) {
    if(!/^vimo:\/\/[0-9]+$/.test(uri))throw Error('native_font_binding_invalid');
    if(explicit[lang]) {result[lang]=explicit[lang];continue;}
    const rid=uri.slice(7), evidence=profile.fontEvidence?.[uri]??profile.fontEvidence?.[lang];
    const expected=evidence?.ref && evidence.ref!==uri ? undefined : evidence?.sha256;
    const candidates=[join(cacheRoot,'lyra-cli/material-cache/font',rid,'font.ttf')];
    async function visit(dir,depth=0) {
      let entries;
      try {entries=await readdir(dir,{withFileTypes:true});}catch(e){if(e.code==='ENOENT')return;throw e;}
      for(const entry of entries.sort((a,b)=>a.name.localeCompare(b.name))) {
        const path=join(dir,entry.name);
        if(entry.isDirectory()&&depth<3)await visit(path,depth+1);
        else if(entry.isFile()&&/\.(otf|ttf)$/i.test(entry.name))candidates.push(path);
      }
    }
    await visit(join(cacheRoot,'artistEffect',rid));
    for(const path of candidates) {
      try {
        if(!(await stat(path)).isFile())continue;
        if(expected&&createHash('sha256').update(await readFile(path)).digest('hex')!==expected)continue;
        result[lang]=path;break;
      }catch(e){if(e.code!=='ENOENT')throw e;}
    }
    if(!result[lang])throw Error('native_font_resource_file_missing_or_hash_mismatch:'+uri);
  }
  return result;
}
