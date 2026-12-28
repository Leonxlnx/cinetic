import React from 'react';
import { Composition } from 'remotion';
import { FILMS } from './films';
import { Joins, joinsMetadata, Sheet, sheetMetadata } from './Sheet';

export const Root: React.FC = () => (
  <>
    {Object.entries(FILMS).map(([id, f]) => (
      <Composition key={id} id={id} component={f.component} durationInFrames={f.duration} fps={f.fps} width={f.width ?? 1920} height={f.height ?? 1080} />
    ))}
    <Composition id="Sheet" component={Sheet} durationInFrames={1} fps={30} width={1920} height={1080} defaultProps={{}} calculateMetadata={sheetMetadata} />
    <Composition id="Joins" component={Joins} durationInFrames={1} fps={30} width={2880} height={1620} defaultProps={{}} calculateMetadata={joinsMetadata} />
  </>
);
