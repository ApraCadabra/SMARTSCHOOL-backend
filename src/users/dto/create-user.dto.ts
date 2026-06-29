import { ApiProperty } from '@nestjs/swagger';
import { IsEmail, IsEnum, IsOptional, IsString, MinLength } from 'class-validator';
import { RoleName } from '../../common/constants/roles';

export class CreateUserDto {
  @ApiProperty()
  @IsEmail()
  email!: string;

  @ApiProperty({ required: false })
  @IsOptional()
  @IsString()
  phoneNumber?: string;

  @ApiProperty()
  @IsString()
  name!: string;

  @ApiProperty({ enum: Object.values(RoleName) })
  @IsEnum(RoleName)
  role!: RoleName;

  @ApiProperty()
  @IsString()
  @MinLength(8)
  password!: string;
}
