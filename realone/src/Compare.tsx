import { useState } from 'react';
import type { CSSProperties } from 'react';
import { Check, ChevronDown, ChevronsLeftRight } from 'lucide-react';
import tutorial from './assets/tutorial.jpg';
import previous from './assets/previous.jpg';
import original from './assets/zip-original.jpg';

const references = [
  { label: 'Tutorial frame', image: tutorial },
  { label: 'Previous render', image: previous },
  { label: 'Original scene', image: original },
];

interface CompareProps {
  selected: number;
  onSelect: (id: number) => void;
  open: boolean;
  onOpen: (open: boolean) => void;
}

export default function Compare({ selected, onSelect, open, onOpen }: CompareProps) {
  const [split, setSplit] = useState(50);
  return (
    <div className="comparison absolute inset-0" style={{ '--split': `${split}%` } as CSSProperties}>
      <img className="reference media" src={references[selected].image} alt={references[selected].label} />
      <div className="split-line"><span><ChevronsLeftRight size={21} /></span></div>
      <input
        type="range" min={0} max={100} step={0.1} value={split}
        aria-label="Compare reference and revised render"
        aria-valuetext={`${Math.round(split)}% ${references[selected].label}`}
        onChange={event => setSplit(Number(event.target.value))}
        onDoubleClick={() => setSplit(50)}
      />
      <div className="comparison-labels flex items-center justify-between">
        <div className="relative" data-menu="source">
          <button type="button" className="source-toggle glass" aria-expanded={open} onClick={() => onOpen(!open)}>
            {references[selected].label} <ChevronDown size={14} />
          </button>
          {open && (
            <div className="popup sources" aria-label="Compare against">
              {references.map(({ label, image }, id) => (
                <button type="button" key={label} aria-pressed={selected === id} onClick={() => { onSelect(id); onOpen(false); }}>
                  <img src={image} alt="" />
                  {label}
                  {selected === id && <Check size={16} className="ml-auto" />}
                </button>
              ))}
            </div>
          )}
        </div>
        <span className="new-label glass">Revised render</span>
      </div>
    </div>
  );
}