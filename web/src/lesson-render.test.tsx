import {describe, expect, it} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {LessonBlockView} from './components';
import {ChordDiagram, Fretboard} from './visuals';

describe('lesson block rendering', () => {
  it.each(['THEORY','EXERCISE','JAM','HINT','AUDIO_FRAGMENT','TAB_FRAGMENT','FRETBOARD','CHORD_DIAGRAM'])(
    'renders %s with missing optional data', type => {
      const html=renderToStaticMarkup(<LessonBlockView block={{type,title:'Title',text:'Text'}}/>);
      expect(html).toContain('Title');
      expect(html).toContain(type.replaceAll('_',' '));
    }
  );
  it('renders source tab and evidence references', () => {
    const html=renderToStaticMarkup(<LessonBlockView block={{
      type:'TAB_FRAGMENT',title:'Tab',text:'Source',tab:'D|--7--|',evidence:['score:2:1-1']
    }}/>);
    expect(html).toContain('D|--7--|');
    expect(html).toContain('score:2:1-1');
  });
  it('keeps hint text hidden until revealed', () => {
    const html=renderToStaticMarkup(<LessonBlockView block={{type:'HINT',title:'Hint',text:'Hidden answer'}}/>);
    expect(html).toContain('Reveal hint');
    expect(html).not.toContain('Hidden answer');
  });
  it('renders diagrams from supplied fingering', () => {
    expect(renderToStaticMarkup(<Fretboard notes={[{string:5,fret:3,note:'C3'}]}/>)).toContain('>C</text>');
    const chord=renderToStaticMarkup(<ChordDiagram frets={[-1,0,2,2,2,0]}/>);
    expect(chord).toContain('×');
    expect(chord).toContain('○');
    expect(chord.match(/<circle/g)).toHaveLength(3);
  });
});
