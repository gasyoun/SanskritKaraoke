"""Exercise the offline editor pipeline and its actual library-download handler."""
from pathlib import Path
import subprocess

APP = Path(__file__).resolve().parents[1] / "src/scripts/app.js"
NODE = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.argv[1], 'utf8');
const extract = (start, end) => {
    const i = source.indexOf(start);
    const j = source.indexOf(end, i + start.length);
    assert.ok(i >= 0 && j > i, start);
    return source.slice(i, j);
};
const fn = name => extract('function ' + name + '(', '\n}\n') + '\n}';
const listeners = {};
const fields = new Map();
const get = id => {
    if (id.startsWith('block-')) return null;
    if (!fields.has(id)) fields.set(id, {value:'', style:{},
        addEventListener(type, cb) { listeners[id + ':' + type] = cb; }});
    return fields.get(id);
};
let download, label;
const sandbox = {
    document: {getElementById:get, fonts:{ready:{then(){}}},
        body:{appendChild(){},removeChild(){}},
        createElement(){return {click(){download.name = this.download;}};}},
    window:{}, Blob, URL:{createObjectURL(blob){ download = {blob}; return 'blob:fixture'; },
        revokeObjectURL(){}},
    DATA:{s1:[],s2:[]}, TAP:{times:{s1:[],s2:[]}}, SCHEME_NAMES:{DEV:'DEV'},
    DEFAULT_PATTERN:[1], _lastVipulaLabel:'',
    transliterateToDev:x=>x, splitVerseHalves:x=>[x,x], devToIast:x=>x,
    syllabifyIast:()=>[{syl:'a',type:'guru'}], adoptEditorSource(){},
    identifyMeterLocal:()=>({label}), getGroupFromLabel:()=>null,
    detectAndMarkVipula(){}, showMsg(message, status){if(status==='err') throw Error(message);},
};
vm.createContext(sandbox);
const setter = source.includes('function setFooterMeter(') ?
    extract('let lastAutomaticFooterMeter', '\nfunction runPipeline(') : '';
vm.runInContext([setter, fn('meterLabelForFooter'), fn('runPipeline'),
    fn('applySettingsToUI'), extract('window.exportToLibrary = function()', '\n};\n') + '\n};'].join('\n'), sandbox);
const listenerStart = "document.getElementById('ft-meter')?.addEventListener('input',";
if (source.includes(listenerStart)) {
    vm.runInContext(extract(listenerStart, '\n});') + '\n});', sandbox);
}
const meter = get('ft-meter');
get('scheme-select').value = 'DEV';
get('lib-id').value = 'meter_fixture';
const build = (text, meterLabel) => {
    get('dev-input').value = text;
    label = meterLabel;
    sandbox.runPipeline();
};
const exported = async () => {
    sandbox.window.exportToLibrary();
    assert.equal(download.name, 'meter_fixture.json');
    assert.equal(download.blob.type, 'application/json');
    return JSON.parse(await download.blob.text()).meter;
};
(async () => {
    build('धर्मक्षेत्रे', 'anuṣṭubh');
    assert.equal(await exported(), 'anuṣṭubh');
    build('कश्चित्कान्ता', 'mandākrāntā');
    assert.equal(await exported(), 'mandākrāntā');

    // Even a manual edit equal to the previous automatic label is user-owned.
    meter.value = 'mandākrāntā';
    listeners['ft-meter:input']?.();
    build('धर्मक्षेत्रे', 'anuṣṭubh');
    assert.equal(await exported(), 'mandākrāntā');

    meter.value = '';
    listeners['ft-meter:input']?.();
    build('धर्मक्षेत्रे', 'anuṣṭubh');
    // A restored label identical to the last auto value is now explicit.
    sandbox.applySettingsToUI({ftMeter:'anuṣṭubh'});
    build('कश्चित्कान्ता', 'mandākrāntā');
    assert.equal(await exported(), 'anuṣṭubh');

    meter.value = '';
    listeners['ft-meter:input']?.();
    build('धर्मक्षेत्रे', 'anuṣṭubh');
    assert.equal(await exported(), 'anuṣṭubh');
    build('नमः', '');
    assert.equal(await exported(), '');
    build('नमः', 'ajñātasamavṛtta');
    assert.equal(await exported(), 'ajñātasamavṛtta');
})().catch(error => { console.error(error); process.exitCode = 1; });
'''


def test_library_export_tracks_verse_meter_and_preserves_user_settings():
    result = subprocess.run(
        ["node", "-e", NODE, str(APP)], capture_output=True, text=True, timeout=15
    )
    assert result.returncode == 0, result.stdout + result.stderr
