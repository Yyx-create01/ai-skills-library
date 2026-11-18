// Safe pipeline: optional collection failures remain visible in report metadata.
'use strict';
const fs = require('fs'), path = require('path');
const {execFileSync} = require('child_process');
const {resolveOutDir} = require('./engine/helpers');
function parseArgs(argv = process.argv.slice(2)) {
  const result = {};
  const flags = new Set(['--skip-keywords','--skip-reviews','--skip-images']);
  const valued = new Set(['--src','--review-src','--product','--name','--seed','--data-dir','--out-dir','--as-of']);
  for (let i=0; i<argv.length; i++) {
    if (flags.has(argv[i])) result[argv[i].slice(2)] = true;
    else if (valued.has(argv[i]) && argv[i+1] && !argv[i+1].startsWith('--')) result[argv[i].slice(2)] = argv[++i];
    else throw new Error('Unknown option or missing value: ' + argv[i]);
  }
  return result;
}
function run(script, args) {
  execFileSync(process.execPath, [path.join(__dirname,script),...args], {cwd:__dirname,stdio:'inherit',timeout:600000,shell:false});
}
function createMinimalConfig(productKey, name, seedKeyword) {
  if (!/^[a-z][a-z0-9_]{0,63}$/.test(productKey)) throw new Error('Invalid product key');
  const file = path.join(__dirname,'config',productKey+'.js');
  if (!fs.existsSync(file)) {
    const data = JSON.stringify({productKey,name,seedKeyword});
    fs.writeFileSync(file, "module.exports = require('./_template')("+data+");\n", {encoding:'utf8',flag:'wx'});
  }
  return file;
}
async function main() {
  const cli = parseArgs();
  const key = cli.product;
  if (!key || !/^[a-z][a-z0-9_]{0,63}$/.test(key)) throw new Error('Use --product <lowercase_key>; optional --src <Excel> for parsing');
  const dataDir = path.resolve(cli['data-dir'] || __dirname), outDir = path.resolve(resolveOutDir(cli['out-dir']));
  fs.mkdirSync(dataDir,{recursive:true});
  const config = require(createMinimalConfig(key,cli.name || key.replace(/_/g,' '),cli.seed));
  const groupsFile = path.join(dataDir,config.data.allGroupsFile);
  const statusFile = path.join(dataDir,'pipeline_status_'+key+'.json');
  const status = {generatedAt:new Date().toISOString(),bsr:'not_run'};
  function save() { fs.writeFileSync(statusFile,JSON.stringify(status,null,2)); }
  function cached(field) {
    const filename = config.data[field];
    if (!filename || !fs.existsSync(path.join(dataDir,filename))) return 'missing';
    const value = JSON.parse(fs.readFileSync(path.join(dataDir,filename),'utf8'));
    return Object.keys(value).length ? 'cached_unverified_date' : 'empty';
  }
  if (cli.src) run('build_data.js',['--src',path.resolve(cli.src),'--product',key,'--data-dir',dataDir]);
  if (!fs.existsSync(groupsFile)) throw new Error('No groups data. Provide --src or an existing canonical groups file.');
  status.groups = cli.src ? 'parsed_excel' : 'cached_unverified_date';
  // Prefer existing evidence from the user's VOC tools. The legacy regex summarizer is opt-in.
  if (cli['review-src'] && !cli['skip-reviews']) {
    run('build_review_summaries.js',['--review-src',path.resolve(cli['review-src']),'--product',key,'--data-dir',dataDir]);
    status.reviewFile = 'legacy_rule_summary_requires_semantic_review';
  } else status.reviewFile = cached('reviewFile');
  if (cli['skip-keywords']) {
    status.keywordDataFile = cached('keywordDataFile'); status.asinKeywordsFile = cached('asinKeywordsFile');
  } else {
    try {
      run('fetch_keywords_aba.js',['--seed',cli.seed || config.seedKeyword || config.name,'--out',path.join(dataDir,config.data.keywordDataFile),'--data-dir',dataDir]);
      status.keywordDataFile = cached('keywordDataFile') === 'empty' ? 'empty' : 'collected';
    } catch { status.keywordDataFile = 'failed'; }
    try {
      run('fetch_asin_keywords.js',['--product',key,'--data-dir',dataDir]);
      const values = Object.values(JSON.parse(fs.readFileSync(path.join(dataDir,config.data.asinKeywordsFile),'utf8')));
      status.asinKeywordsFile = values.some(v=>v.status==='failed') ? 'partial_failure' : values.some(v=>v.keywords?.length) ? 'collected' : 'empty';
    } catch { status.asinKeywordsFile = 'failed'; }
  }
  save();
  const args = [key,'--data-dir',dataDir,'--out-dir',outDir];
  if (cli['as-of']) args.push('--as-of',cli['as-of']);
  if (cli['skip-images']) args.push('--skip-images');
  run('run_report.js',args);
}
module.exports = {parseArgs,createMinimalConfig};
if (require.main === module) main().catch(e=>{console.error(e.message);process.exitCode=1;});
