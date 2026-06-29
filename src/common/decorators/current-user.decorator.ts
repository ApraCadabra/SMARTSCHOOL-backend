import { createParamDecorator, ExecutionContext } from '@nestjs/common';

export const CurrentUser = createParamDecorator((data: string | undefined, context: ExecutionContext) => {
  const request = context.switchToHttp().getRequest<{ user?: Record<string, unknown> }>();
  if (!request.user) {
    return undefined;
  }

  return data ? request.user[data] : request.user;
});
