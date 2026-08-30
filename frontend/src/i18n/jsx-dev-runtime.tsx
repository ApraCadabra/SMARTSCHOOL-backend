import type { JSX as ReactJsx, ReactNode } from 'react'
import { Fragment, jsxDEV as reactJsxDev } from 'react/jsx-dev-runtime'

import { LocalizedText } from './LocalizedText'

export { Fragment }

export namespace JSX {
  export type Element = ReactNode
  export interface IntrinsicElements extends ReactJsx.IntrinsicElements {}
  export interface IntrinsicAttributes extends ReactJsx.IntrinsicAttributes {}
  export interface ElementChildrenAttribute extends ReactJsx.ElementChildrenAttribute {}
}

type PropsWithChildren = { children?: ReactNode }

function localizeChild(child: ReactNode): ReactNode {
  if (typeof child === 'string') return reactJsxDev(LocalizedText, { value: child }, undefined, false, undefined, undefined)
  if (Array.isArray(child)) return child.map(localizeChild)
  return child
}

function localizeChildren<Props>(props: Props): Props {
  if (!props || typeof props !== 'object' || !('children' in props)) return props
  const typedProps = props as PropsWithChildren
  const children = localizeChild(typedProps.children)
  return children === typedProps.children ? props : { ...typedProps, children } as Props
}

export const jsxDEV: typeof reactJsxDev = (type, props, key, isStaticChildren, source, self) =>
  reactJsxDev(type, localizeChildren(props), key, isStaticChildren, source, self)
