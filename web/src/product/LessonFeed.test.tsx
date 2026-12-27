import {describe,expect,it} from 'vitest';
import {feedLessons} from './LessonFeed';

describe('lesson feed',()=>{
 it('handles an empty catalog',()=>{
  const lessons=feedLessons([]);
  expect(lessons).toHaveLength(0);
 });
 it('links completed generated lessons to their own routes',()=>{
  const lessons=feedLessons([{id:'gimme-shelter',metadata:{title:'Gimme Shelter',artist:'The Rolling Stones'}}]);
  expect(lessons[0]).toMatchObject({title:'Gimme Shelter',artist:'The Rolling Stones',path:'/lessons/gimme-shelter/explore',kind:'generated'});
 });
});
