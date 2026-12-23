#version 300 es

/**
  * This Vertex Shader supports:
  * - Output of vertex coordinate as gl_Position without transformation,
  *   as well as texture coordinates.
  */

//START INCLUDE RefEnvironment.inc
/*
 * Candera shader environment definitions.
 */

#ifndef GL_ES

// An OpenGL environment might not support precision qualifiers. Thus, define them to void.
#define lowp 
#define mediump 
#define highp 
#define precision

#endif
//END INCLUDE

/*
 * Inputs
 */
in vec4 a_Position;
in vec2 a_TextureCoordinate;

/*
 * Outputs
 */
out vec2 v_TexCoord;

/*---------------------------------- MAIN ------------------------------------*/
void main(void)
{
    gl_Position = a_Position;
    v_TexCoord = a_TextureCoordinate;
}
