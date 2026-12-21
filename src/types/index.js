// Question-type registry: one renderer and one grader per `type`. Add a type here and nowhere else.
import { choice } from './choice.jsx';
import { essay } from './essay.jsx';
import { numeric } from './numeric.jsx';
import { open } from './open.jsx';

export const TYPES = { mcq: choice, multi: choice, numeric, essay, open };
