import {Link} from 'react-router-dom';

export function BackingTrackWorkspace({onNavigate}:{onNavigate?:(stage:"practice"|"improvisation")=>void}){
 return <section className="work-surface backing-track-workspace">
  <span className="micro">BACKING TRACK · В РАЗРАБОТКЕ</span>
  <h2>Сопровождение без твоей партии</h2>
  <p>Цель — сыграть изученную партию или свой вариант под остальные инструменты композиции.</p>
  <h3>Как получить минусовку</h3>
  <ol>
   <li><b>Готовая дорожка.</b> Найти доступную для использования минусовку без нужной гитары
    и проверить её темп, структуру и совпадение с уроком.</li>
   <li><b>Разделение с помощью ML.</b> Если доступен полный микс, попробовать локальное разделение
    на инструментальные дорожки. Проверить, удалось ли убрать нужную гитару и сохранить остальные партии.</li>
   <li><b>Синтез по GP3.</b> Можно подготовить учебное сопровождение из остальных партий партитуры.
    Оно будет звучать как синтез, без оригинального исполнения.</li>
  </ol>
  <p>После подготовки понадобятся проверка синхронизации, выбор отключаемой партии и плеер с повтором участка.</p>
  <p><b>Режим Backing Track находится в разработке.</b> Мы готовим способ получить сопровождение без выбранной гитары. Пока можно продолжить работу с партиями.</p>
  <div className="help-actions">{onNavigate?<><button onClick={()=>onNavigate("practice")}>← Practice</button><button onClick={()=>onNavigate("improvisation")}>Improvisation →</button></>:<><Link to="/learn/practice">← Practice</Link><Link to="/learn/improvisation">Improvisation →</Link></>}</div>
 </section>;
}
